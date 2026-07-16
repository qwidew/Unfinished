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
                    result.add(x); // Fixed: was recursively calling flatten on non-list elements
                }
            }
            return result;
        } else {
            return arr; // Fixed: was recursively calling itself infinitely
        }
    }
}