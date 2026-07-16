import java_programs.*;
import java.util.*;
public class BITCOUNT_Test_0008 {
    public static void main(String[] a) {
        try {
            BITCOUNT obj = new BITCOUNT();
            int result = obj.bitcount(-1387944723);
            if (result == 17) {
                System.out.println("PASS");
            } else {
                System.out.println("FAIL:" + result);
            }
        } catch (Throwable e) {
            System.out.println("FAIL:" + e.getClass().getName());
        }
    }
}
