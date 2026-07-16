import java_programs.*;
import java.util.*;
public class FIND_FIRST_IN_SORTED_Test_0002 {
    public static void main(String[] a) {
        try {
            FIND_FIRST_IN_SORTED obj = new FIND_FIRST_IN_SORTED();
            int result = obj.find_first_in_sorted(new int[]{4, 4, 7, 11, 11, 11, 13, 13, 13}, -9);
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
