import java_programs.*;
import java.util.*;
public class GCD_Test_0018 {
    public static void main(String[] a) {
        try {
            GCD obj = new GCD();
            int result = obj.gcd(-88, -68);
            System.out.println("PASS");
        } catch (Throwable e) {
            System.out.println("FAIL:" + e.getClass().getName());
        }
    }
}
