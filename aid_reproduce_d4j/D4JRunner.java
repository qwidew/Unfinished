import java.lang.reflect.Array;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * D4J 方法运行器 — 通过反射调用 D4J 项目中的静态方法。
 *
 * 用法:
 *   java -cp <classpath> D4JRunner <全限定类名> <方法名> '<JSON 参数数组>'
 *
 * 示例:
 *   java -cp ... D4JRunner org.apache.commons.lang3.StringUtils isEmpty '[""]'
 */
public class D4JRunner {

    private static final Set<String> INT_TYPES = new HashSet<>(Arrays.asList(
        "int", "java.lang.Integer", "short", "java.lang.Short", "byte", "java.lang.Byte"
    ));
    private static final Set<String> LONG_TYPES = new HashSet<>(Arrays.asList(
        "long", "java.lang.Long"
    ));
    private static final Set<String> DOUBLE_TYPES = new HashSet<>(Arrays.asList(
        "double", "java.lang.Double", "float", "java.lang.Float"
    ));
    private static final Set<String> BOOL_TYPES = new HashSet<>(Arrays.asList(
        "boolean", "java.lang.Boolean"
    ));

    public static void main(String[] args) throws Exception {
        if (args.length < 3) {
            System.err.println("用法: D4JRunner <类名> <方法名> '<JSON 参数>'");
            System.exit(1);
        }

        String className = args[0];
        String methodName = args[1];
        String jsonArgs = args[2];

        Class<?> clazz = Class.forName(className);
        String json = jsonArgs;
        // 如果参数从文件读
        // if jsonArgs starts with @, read from file

        // 解析 JSON 参数数组
        List<Object> parsedArgs = parseJsonArray(json);

        // 寻找匹配的方法
        Method bestMethod = findMethod(clazz, methodName, parsedArgs);
        if (bestMethod == null) {
            System.err.println("找不到匹配的方法: " + methodName
                + " with " + parsedArgs.size() + " params in " + className);
            System.exit(1);
        }

        // 转换参数类型
        Object[] converted = convertArgs(bestMethod.getParameterTypes(), parsedArgs);

        // 调用
        Object result = bestMethod.invoke(null, converted);

        // 输出结果
        if (result == null) {
            System.out.println("null");
        } else if (result.getClass().isArray()) {
            // 数组转 JSON
            System.out.println(arrayToJson(result));
        } else if (result instanceof List) {
            System.out.println(listToJson((List<?>) result));
        } else {
            System.out.println(result.toString());
        }
    }

    /** 解析简易 JSON 数组（支持数字、字符串、布尔、null、嵌套数组） */
    static List<Object> parseJsonArray(String json) {
        List<Object> result = new ArrayList<>();
        json = json.trim();
        if (!json.startsWith("[") || !json.endsWith("]")) {
            throw new IllegalArgumentException("不是 JSON 数组: " + json);
        }
        json = json.substring(1, json.length() - 1).trim();
        if (json.isEmpty()) return result;

        // 简易 tokenizer
        int i = 0;
        while (i < json.length()) {
            char c = json.charAt(i);
            if (c == ' ' || c == '\t' || c == '\n' || c == ',') { i++; continue; }

            if (c == '"') {
                // 字符串
                StringBuilder sb = new StringBuilder();
                i++;
                while (i < json.length()) {
                    char ch = json.charAt(i);
                    if (ch == '"') { i++; break; }
                    if (ch == '\\') { i++; if (i < json.length()) sb.append(json.charAt(i)); i++; continue; }
                    sb.append(ch);
                    i++;
                }
                result.add(sb.toString());
            } else if (c == '[') {
                // 嵌套数组
                int depth = 1;
                int start = i;
                i++;
                while (i < json.length() && depth > 0) {
                    if (json.charAt(i) == '[') depth++;
                    else if (json.charAt(i) == ']') depth--;
                    i++;
                }
                String inner = json.substring(start, i);
                result.add(parseJsonArray(inner));
            } else if (c == 't' && json.startsWith("true", i)) {
                result.add(true);
                i += 4;
            } else if (c == 'f' && json.startsWith("false", i)) {
                result.add(false);
                i += 5;
            } else if (c == 'n' && json.startsWith("null", i)) {
                result.add(null);
                i += 4;
            } else {
                // 数字
                int start = i;
                boolean isFloat = false;
                while (i < json.length() && json.charAt(i) != ',' && json.charAt(i) != ']'
                    && json.charAt(i) != ' ') {
                    if (json.charAt(i) == '.') isFloat = true;
                    i++;
                }
                String num = json.substring(start, i);
                if (isFloat) {
                    result.add(Double.parseDouble(num));
                } else {
                    result.add(Long.parseLong(num));
                }
            }
        }
        return result;
    }

    /** 寻找参数数量匹配的方法 */
    static Method findMethod(Class<?> clazz, String name, List<Object> args) {
        Method best = null;
        for (Method m : clazz.getMethods()) {
            if (!m.getName().equals(name)) continue;
            if (!m.getReturnType().equals(void.class)
                && m.getParameterCount() != args.size()) continue;
            // void 方法特殊处理
            if (m.getReturnType().equals(void.class) && m.getParameterCount() == args.size()) {
                best = m;
                continue;
            }
            if (m.getParameterCount() == args.size()) {
                // 检查参数类型兼容性
                Class<?>[] paramTypes = m.getParameterTypes();
                boolean compatible = true;
                for (int i = 0; i < args.size(); i++) {
                    if (!isCompatible(paramTypes[i], args.get(i))) {
                        compatible = false;
                        break;
                    }
                }
                if (compatible) {
                    best = m;
                    break;
                }
            }
        }
        return best;
    }

    static boolean isCompatible(Class<?> paramType, Object arg) {
        if (arg == null) return !paramType.isPrimitive();
        String typeName = paramType.getTypeName();
        if (INT_TYPES.contains(typeName)) return arg instanceof Long || arg instanceof Integer;
        if (LONG_TYPES.contains(typeName)) return arg instanceof Long || arg instanceof Integer;
        if (DOUBLE_TYPES.contains(typeName)) return arg instanceof Double || arg instanceof Long || arg instanceof Integer;
        if (BOOL_TYPES.contains(typeName)) return arg instanceof Boolean;
        if (paramType == String.class) return arg instanceof String;
        if (paramType.isArray()) return arg instanceof List;
        if (List.class.isAssignableFrom(paramType)) return arg instanceof List;
        return true;
    }

    static Object[] convertArgs(Class<?>[] paramTypes, List<Object> args) {
        Object[] result = new Object[args.size()];
        for (int i = 0; i < args.size(); i++) {
            result[i] = convertArg(paramTypes[i], args.get(i));
        }
        return result;
    }

    @SuppressWarnings("unchecked")
    static Object convertArg(Class<?> targetType, Object arg) {
        if (arg == null) return null;

        String typeName = targetType.getTypeName();

        // 基本数字类型
        if (typeName.equals("int") || typeName.equals("java.lang.Integer") || typeName.equals("short") || typeName.equals("byte")) {
            return ((Number) arg).intValue();
        }
        if (typeName.equals("long") || typeName.equals("java.lang.Long")) {
            return ((Number) arg).longValue();
        }
        if (typeName.equals("double") || typeName.equals("java.lang.Double")) {
            return ((Number) arg).doubleValue();
        }
        if (typeName.equals("float") || typeName.equals("java.lang.Float")) {
            return ((Number) arg).floatValue();
        }
        if (typeName.equals("boolean") || typeName.equals("java.lang.Boolean")) {
            return arg;
        }
        if (targetType == String.class) {
            return arg.toString();
        }

        // 数组类型
        if (targetType.isArray()) {
            Class<?> compType = targetType.getComponentType();
            List<?> listArg = (List<?>) arg;
            Object array = Array.newInstance(compType, listArg.size());
            for (int j = 0; j < listArg.size(); j++) {
                Array.set(array, j, convertArg(compType, listArg.get(j)));
            }
            return array;
        }

        // ArrayList 等集合类型
        if (List.class.isAssignableFrom(targetType)) {
            List<?> listArg = (List<?>) arg;
            return new ArrayList<>(listArg);
        }

        // 兜底：用 toString
        return arg;
    }

    static String arrayToJson(Object array) {
        int len = Array.getLength(array);
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < len; i++) {
            if (i > 0) sb.append(",");
            Object elem = Array.get(array, i);
            if (elem == null) sb.append("null");
            else if (elem instanceof Number || elem instanceof Boolean) sb.append(elem);
            else if (elem.getClass().isArray()) sb.append(arrayToJson(elem));
            else sb.append("\"").append(escapeJson(elem.toString())).append("\"");
        }
        sb.append("]");
        return sb.toString();
    }

    static String listToJson(List<?> list) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < list.size(); i++) {
            if (i > 0) sb.append(",");
            Object elem = list.get(i);
            if (elem == null) sb.append("null");
            else if (elem instanceof Number || elem instanceof Boolean) sb.append(elem);
            else if (elem instanceof List) sb.append(listToJson((List<?>) elem));
            else if (elem.getClass().isArray()) sb.append(arrayToJson(elem));
            else sb.append("\"").append(escapeJson(elem.toString())).append("\"");
        }
        sb.append("]");
        return sb.toString();
    }

    static String escapeJson(String s) {
        return s.replace("\\", "\\\\").replace("\"", "\\\"")
            .replace("\n", "\\n").replace("\t", "\\t");
    }
}
