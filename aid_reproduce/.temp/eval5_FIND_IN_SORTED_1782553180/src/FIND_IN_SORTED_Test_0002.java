import java_programs.*;
import java.util.*;
public class FIND_IN_SORTED_Test_0002 {
    public static void main(String[] a) {
        try {
            FIND_IN_SORTED obj = new FIND_IN_SORTED();
            int result = obj.binsearch(new int[]{-99, -91, -90, -89, -88, -83, -78, -68, -60}, 6, 2, 7);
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
