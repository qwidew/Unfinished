import java_programs.*;
import java.util.*;
public class GCD_Test_0009 {
    public static void main(String[] a) {
        try {
            GCD obj = new GCD();
            int result = obj.gcd(-35, -100);
            System.out.println("PASS");
        } catch (Throwable e) {
            System.out.println("FAIL:" + e.getClass().getName());
        }
    }
}
