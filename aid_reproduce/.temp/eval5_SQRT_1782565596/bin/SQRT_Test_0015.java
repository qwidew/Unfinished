import java_programs.*;
import java.util.*;
public class SQRT_Test_0015 {
    public static void main(String[] a) {
        try {
            SQRT obj = new SQRT();
            double result = obj.sqrt(878.8155037072461, 1.3729694865748464e-06);
            double _expected = 29.64482254470837;
            if (Math.abs(result - _expected) < 1e-9) {
                System.out.println("PASS");
            } else {
                System.out.println("FAIL:" + result);
            }
        } catch (Throwable e) {
            System.out.println("FAIL:" + e.getClass().getName());
        }
    }
}
