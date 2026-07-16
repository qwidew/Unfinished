import java_programs.*;
import java.util.*;
public class SQRT_Test_0006 {
    public static void main(String[] a) {
        try {
            SQRT obj = new SQRT();
            double result = obj.sqrt(177.85609391424106, 2.1295214728583342e-09);
            double _expected = 13.336269865080006;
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
