package java_programs;
import java.util.*;

public class FLATTEN {
    public static Object flatten(Object arr) {
        if (arr instanceof ArrayList) {
            ArrayList<?> narr = (ArrayList<?>) arr;
            ArrayList<Object> result = new ArrayList<>();
            for (Object x : narr) {
                if (x instanceof ArrayList) {
                    result.addAll((ArrayList<?>) flatten(x));
                } else {
                    result.add(x);
                }
            }
            return result;
        } else {
            return arr;
        }
    }
}