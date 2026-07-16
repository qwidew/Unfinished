import java_programs.*;
import java.util.*;
public class BITCOUNT_Test_0005 {
    public static void main(String[] a) {
        try {
            BITCOUNT obj = new BITCOUNT();
            int result = obj.bitcount(474880718);
            if (result == 15) {
                System.out.println("PASS");
            } else {
                System.out.println("FAIL:" + result);
            }
        } catch (Throwable e) {
            System.out.println("FAIL:" + e.getClass().getName());
        }
    }
}
