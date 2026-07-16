import java_programs.*;
import java.util.*;
public class GCD_Test_0015 {
    public static void main(String[] a) {
        try {
            GCD obj = new GCD();
            int result = obj.gcd(-4, -8);
            if (result == 4) {
                System.out.println("PASS");
            } else {
                System.out.println("FAIL:" + result);
            }
        } catch (Throwable e) {
            System.out.println("FAIL:" + e.getClass().getName());
        }
    }
}
