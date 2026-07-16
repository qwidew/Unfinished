import java_programs.*;
import java.util.*;
public class FIND_FIRST_IN_SORTED_Test_0009 {
    public static void main(String[] a) {
        try {
            FIND_FIRST_IN_SORTED obj = new FIND_FIRST_IN_SORTED();
            int result = obj.find_first_in_sorted(new int[]{10, 10, 13, 13}, -14);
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
