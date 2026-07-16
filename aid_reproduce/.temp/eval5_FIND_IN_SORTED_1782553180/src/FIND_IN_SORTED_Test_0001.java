import java_programs.*;
import java.util.*;
public class FIND_IN_SORTED_Test_0001 {
    public static void main(String[] a) {
        try {
            FIND_IN_SORTED obj = new FIND_IN_SORTED();
            int result = obj.binsearch(new int[]{-96, -91, -85, -76, -75, -73, -66, -62, -57}, 6, 7, 8);
            if (result == -1) {
                System.out.println("PASS");
            } else {
                System.out.println("FAIL:" + result);
            }
        } catch (Throwable e) {
            System.out.println("FAIL:" + e.getClass().getName());
        }
    }
}
