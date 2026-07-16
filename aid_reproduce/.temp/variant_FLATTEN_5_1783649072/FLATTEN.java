package java_programs;
import java.util.*;

public class FLATTEN {
    public static Object flatten(Object arr) {
        if (arr instanceof ArrayList) {
            ArrayList narr = (ArrayList) arr;
            ArrayList result = new ArrayList(50);
            for (Object x : narr) {
                if (x instanceof ArrayList) {
                    result.addAll((ArrayList) flatten(x));
                } else {
                    result.add(x);  // fixed: directly add non-ArrayList elements instead of recursively calling flatten(x)
                }
            }
            return result;
        } else {
            return arr;  // fixed: return the non-ArrayList input unchanged instead of infinite recursion
        }
    }
}