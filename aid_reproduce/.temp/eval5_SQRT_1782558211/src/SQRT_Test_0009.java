import java_programs.*;
import java.util.*;
public class SQRT_Test_0009 {
    public static void main(String[] a) {
        try {
            SQRT obj = new SQRT();
            double result = obj.sqrt(281.4196352743552, 0.6071162119154498);
            double _expected = 16.791282742489315;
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
