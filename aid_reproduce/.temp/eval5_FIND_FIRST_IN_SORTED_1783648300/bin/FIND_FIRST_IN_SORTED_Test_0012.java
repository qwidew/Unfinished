import java_programs.*;
import java.util.*;
public class FIND_FIRST_IN_SORTED_Test_0012 {
    public static void main(String[] a) {
        try {
            FIND_FIRST_IN_SORTED obj = new FIND_FIRST_IN_SORTED();
            int result = obj.find_first_in_sorted(new int[]{1, 1, 4, 5, 9, 9, 9, 12, 12, 17}, -8);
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
