import java_programs.*;
import java.util.*;
public class SQRT_Test_0000 {
    public static void main(String[] a) {
        try {
            SQRT obj = new SQRT();
            double result = obj.sqrt(155.95435009890656, 0.8216783254756023);
            double _expected = 12.488976569655934;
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
