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
                    result.add(x); // Fix: directly add non-ArrayList element, not recursive call
                }
            }
            return result;
        } else {
            return arr; // Fix: return the non-ArrayList input directly, avoiding infinite recursion
        }
    }
}