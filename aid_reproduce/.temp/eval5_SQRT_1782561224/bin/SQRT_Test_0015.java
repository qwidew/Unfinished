import java_programs.*;
import java.util.*;
public class SQRT_Test_0015 {
    public static void main(String[] a) {
        try {
            SQRT obj = new SQRT();
            double result = obj.sqrt(517.8664687040433, 0.00934671186972977);
            double _expected = 22.756679657521826;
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
