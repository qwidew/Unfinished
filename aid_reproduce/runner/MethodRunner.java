import java.lang.reflect.*;
import java.util.*;
import java.io.*;

/**
 * 通过反射执行 QuixBugs Java 方法的辅助工具。
 * 编译一次，重复使用。
 *
 * 用法:
 *   java MethodRunner <class_name> <method_name> '<json_args>'
 *
 * 示例:
 *   java MethodRunner java_programs.GCD gcd '[17, 0]'
 *   java MethodRunner java_programs.FIND_FIRST_IN_SORTED find_first_in_sorted '[[3,4,5,5,5,5,6], 5]'
 *
 * 输出:
 *   方法返回值的 JSON 表示（stdout）
 *   错误信息（stderr）
 */
public class MethodRunner {

    public static void main(String[] args) throws Exception {
        if (args.length < 3) {
            System.err.println("Usage: java MethodRunner <class> <method> '<json_args>'");
            System.exit(1);
        }

        String className = args[0];
        String methodName = args[1];
        String jsonArgs = args[2];

        // 用递归下降解析 JSON
        Object parsed = parseJson(new JsonReader(jsonArgs));

        Class<?> clazz = Class.forName(className);

        // parsed 应该是一个数组（参数列表）
        if (!(parsed instanceof List)) {
            System.err.println("Error: args must be a JSON array");
            System.exit(1);
        }
        List<Object> argList = (List<Object>) parsed;

        // 根据参数名和数量找方法
        Method method = findMethodByName(clazz, methodName, argList.size());
        if (method == null) {
            System.err.println("Error: method " + methodName + " with " + argList.size() + " params not found in " + className);
            System.exit(1);
        }

        // 类型转换
        Object[] convertedArgs = convertArgs(argList, method.getParameterTypes());

        // 调用（假定为静态方法）
        Object result = method.invoke(null, convertedArgs);

        // 输出结果
        System.out.println(toJsonString(result));
    }

    // ============ JSON 递归下降解析器 ============

    static class JsonReader {
        String json;
        int pos;

        JsonReader(String json) {
            this.json = json.trim();
            this.pos = 0;
        }

        char peek() {
            skipWs();
            return pos < json.length() ? json.charAt(pos) : '\0';
        }

        char next() {
            char c = peek();
            if (c != '\0') pos++;
            return c;
        }

        void skipWs() {
            while (pos < json.length() && Character.isWhitespace(json.charAt(pos))) {
                pos++;
            }
        }

        void expect(char c) {
            char got = next();
            if (got != c) {
                throw new RuntimeException("Expected '" + c + "' but got '" + got + "' at pos " + pos);
            }
        }
    }

    static Object parseJson(JsonReader r) {
        char c = r.peek();
        switch (c) {
            case '[': return parseArray(r);
            case '{': return parseObject(r);
            case '"': return parseString(r);
            case 't': case 'f': return parseBoolean(r);
            case 'n': return parseNull(r);
            case '-': case '0': case '1': case '2': case '3': case '4':
            case '5': case '6': case '7': case '8': case '9':
                return parseNumber(r);
            default:
                throw new RuntimeException("Unexpected char '" + c + "' at pos " + r.pos);
        }
    }

    static List<Object> parseArray(JsonReader r) {
        r.expect('[');
        List<Object> list = new ArrayList<>();
        if (r.peek() == ']') {
            r.next();
            return list;
        }
        while (true) {
            list.add(parseJson(r));
            char c = r.next();
            if (c == ']') break;
            if (c != ',') throw new RuntimeException("Expected ',' or ']' at pos " + r.pos);
        }
        return list;
    }

    static Map<String, Object> parseObject(JsonReader r) {
        r.expect('{');
        Map<String, Object> map = new LinkedHashMap<>();
        if (r.peek() == '}') {
            r.next();
            return map;
        }
        while (true) {
            String key = (String) parseJson(r);
            r.expect(':');
            Object val = parseJson(r);
            map.put(key, val);
            char c = r.next();
            if (c == '}') break;
            if (c != ',') throw new RuntimeException("Expected ',' or '}' at pos " + r.pos);
        }
        return map;
    }

    static String parseString(JsonReader r) {
        r.expect('"');
        StringBuilder sb = new StringBuilder();
        while (true) {
            if (r.pos >= r.json.length()) throw new RuntimeException("Unterminated string");
            char c = r.json.charAt(r.pos++);
            if (c == '"') break;
            if (c == '\\') {
                char next = r.json.charAt(r.pos++);
                switch (next) {
                    case '"': sb.append('"'); break;
                    case '\\': sb.append('\\'); break;
                    case '/': sb.append('/'); break;
                    case 'b': sb.append('\b'); break;
                    case 'f': sb.append('\f'); break;
                    case 'n': sb.append('\n'); break;
                    case 'r': sb.append('\r'); break;
                    case 't': sb.append('\t'); break;
                    case 'u':
                        String hex = r.json.substring(r.pos, r.pos + 4);
                        sb.append((char) Integer.parseInt(hex, 16));
                        r.pos += 4;
                        break;
                    default: sb.append(next);
                }
            } else {
                sb.append(c);
            }
        }
        return sb.toString();
    }

    static Number parseNumber(JsonReader r) {
        int start = r.pos;
        if (r.peek() == '-') r.pos++;
        while (r.pos < r.json.length() && Character.isDigit(r.json.charAt(r.pos))) r.pos++;
        boolean isDouble = false;
        if (r.pos < r.json.length() && r.json.charAt(r.pos) == '.') {
            isDouble = true;
            r.pos++;
            while (r.pos < r.json.length() && Character.isDigit(r.json.charAt(r.pos))) r.pos++;
        }
        if (r.pos < r.json.length() && (r.json.charAt(r.pos) == 'e' || r.json.charAt(r.pos) == 'E')) {
            isDouble = true;
            r.pos++;
            if (r.pos < r.json.length() && (r.json.charAt(r.pos) == '+' || r.json.charAt(r.pos) == '-')) r.pos++;
            while (r.pos < r.json.length() && Character.isDigit(r.json.charAt(r.pos))) r.pos++;
        }
        String numStr = r.json.substring(start, r.pos);
        if (isDouble) {
            return Double.parseDouble(numStr);
        } else {
            long val = Long.parseLong(numStr);
            if (val >= Integer.MIN_VALUE && val <= Integer.MAX_VALUE) {
                return (int) val;
            }
            return val;
        }
    }

    static Boolean parseBoolean(JsonReader r) {
        if (r.json.startsWith("true", r.pos)) {
            r.pos += 4;
            return Boolean.TRUE;
        }
        if (r.json.startsWith("false", r.pos)) {
            r.pos += 5;
            return Boolean.FALSE;
        }
        throw new RuntimeException("Expected boolean at pos " + r.pos);
    }

    static Object parseNull(JsonReader r) {
        if (r.json.startsWith("null", r.pos)) {
            r.pos += 4;
            return null;
        }
        throw new RuntimeException("Expected null at pos " + r.pos);
    }

    // ============ 类型转换 ============

    static Object[] convertArgs(List<Object> args, Class<?>[] paramTypes) {
        Object[] result = new Object[paramTypes.length];
        for (int i = 0; i < paramTypes.length; i++) {
            if (i < args.size()) {
                result[i] = convertValue(args.get(i), paramTypes[i]);
            } else {
                result[i] = null;
            }
        }
        return result;
    }

    @SuppressWarnings("unchecked")
    static Object convertValue(Object value, Class<?> targetType) {
        if (value == null) return null;

        // 原始类型 → 包装类型映射
        if (targetType == int.class) targetType = Integer.class;
        else if (targetType == long.class) targetType = Long.class;
        else if (targetType == double.class) targetType = Double.class;
        else if (targetType == boolean.class) targetType = Boolean.class;
        else if (targetType == byte.class) targetType = Byte.class;
        else if (targetType == short.class) targetType = Short.class;
        else if (targetType == float.class) targetType = Float.class;
        else if (targetType == char.class) targetType = Character.class;

        // 直接类型匹配
        if (targetType.isInstance(value)) {
            return value;
        }

        // Number → 具体数值类型
        if (value instanceof Number) {
            Number num = (Number) value;
            if (targetType == Integer.class) return num.intValue();
            if (targetType == Long.class) return num.longValue();
            if (targetType == Double.class) return num.doubleValue();
            if (targetType == Float.class) return num.floatValue();
            if (targetType == Short.class) return num.shortValue();
            if (targetType == Byte.class) return num.byteValue();
        }

        // JSON 数组 → int[]
        if (targetType == int[].class && value instanceof List) {
            List<Object> list = (List<Object>) value;
            int[] arr = new int[list.size()];
            for (int i = 0; i < list.size(); i++) {
                arr[i] = ((Number) list.get(i)).intValue();
            }
            return arr;
        }

        // JSON 数组 → String[]
        if (targetType == String[].class && value instanceof List) {
            List<Object> list = (List<Object>) value;
            return list.toArray(new String[0]);
        }

        // JSON 数组 → ArrayList
        if (targetType == ArrayList.class && value instanceof List) {
            List<Object> list = (List<Object>) value;
            ArrayList<Object> al = new ArrayList<>();
            for (Object item : list) {
                // 递归转换嵌套元素
                al.add(item);
            }
            return al;
        }

        // JSON 数组 → List 接口
        if (targetType == List.class && value instanceof List) {
            return value;
        }

        // JSON 对象 → HashMap
        if (targetType == Map.class && value instanceof Map) {
            return value;
        }
        if (targetType == HashMap.class && value instanceof Map) {
            return new HashMap<>((Map) value);
        }

        // String 到其他类型
        if (value instanceof String) {
            String s = (String) value;
            if (targetType == Character.class) return s.charAt(0);
        }

        // 对未知类型，尝试使用 valueOf 或构造器
        try {
            if (targetType == String.class) return value.toString();
            Method valueOf = targetType.getMethod("valueOf", String.class);
            if (valueOf != null && Modifier.isStatic(valueOf.getModifiers())) {
                return valueOf.invoke(null, value.toString());
            }
        } catch (Exception e) {
            // ignore
        }

        // 兜底：原值返回（可能 ClassCastException）
        return value;
    }

    // ============ 方法查找 ============

    static Method findMethodByName(Class<?> clazz, String name, int paramCount) {
        for (Method m : clazz.getMethods()) {
            if (m.getName().equals(name) && m.getParameterCount() == paramCount) {
                return m;
            }
        }
        // 放宽匹配：名称忽略大小写
        for (Method m : clazz.getMethods()) {
            if (m.getName().equalsIgnoreCase(name) && m.getParameterCount() == paramCount) {
                return m;
            }
        }
        return null;
    }

    // ============ 结果序列化为 JSON ============

    @SuppressWarnings("unchecked")
    static String toJsonString(Object obj) {
        if (obj == null) return "null";
        if (obj instanceof String) {
            return "\"" + escapeJson((String) obj) + "\"";
        }
        if (obj instanceof Boolean) return obj.toString();
        if (obj instanceof Number) {
            if (obj instanceof Double || obj instanceof Float) {
                double d = ((Number) obj).doubleValue();
                if (d == Math.floor(d) && !Double.isInfinite(d)) {
                    return String.valueOf((long) d);
                }
                return obj.toString();
            }
            return obj.toString();
        }
        if (obj.getClass().isArray()) {
            StringBuilder sb = new StringBuilder("[");
            int len = Array.getLength(obj);
            for (int i = 0; i < len; i++) {
                if (i > 0) sb.append(", ");
                sb.append(toJsonString(Array.get(obj, i)));
            }
            sb.append("]");
            return sb.toString();
        }
        if (obj instanceof Collection) {
            StringBuilder sb = new StringBuilder("[");
            boolean first = true;
            for (Object item : (Collection<Object>) obj) {
                if (!first) sb.append(", ");
                sb.append(toJsonString(item));
                first = false;
            }
            sb.append("]");
            return sb.toString();
        }
        if (obj instanceof Map) {
            StringBuilder sb = new StringBuilder("{");
            boolean first = true;
            for (Map.Entry<Object, Object> entry : ((Map<Object, Object>) obj).entrySet()) {
                if (!first) sb.append(", ");
                sb.append(toJsonString(entry.getKey().toString())).append(": ").append(toJsonString(entry.getValue()));
                first = false;
            }
            sb.append("}");
            return sb.toString();
        }
        // 兜底：用 toString
        return "\"" + escapeJson(obj.toString()) + "\"";
    }

    static String escapeJson(String s) {
        return s.replace("\\", "\\\\")
                .replace("\"", "\\\"")
                .replace("\n", "\\n")
                .replace("\r", "\\r")
                .replace("\t", "\\t");
    }
}
