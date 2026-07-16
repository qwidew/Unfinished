import java_programs.*;
import java.util.*;
public class GCD_Test_0002 {
    public static void main(String[] a) {
        try {
            GCD obj = new GCD();
            int result = obj.gcd(93, -54);
            if (result == 3) {
                System.out.println("PASS");
            } else {
                System.out.println("FAIL:" + result);
            }
        } catch (Throwable e) {
            System.out.println("FAIL:" + e.getClass().getName());
        }
    }
}
