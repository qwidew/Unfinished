import java_programs.*;
import java.util.*;
public class FIND_IN_SORTED_Test_0000 {
    public static void main(String[] a) {
        try {
            FIND_IN_SORTED obj = new FIND_IN_SORTED();
            int result = obj.binsearch(new int[]{0, 5, 13, 16, 17, 24}, 15, 1, 4);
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
