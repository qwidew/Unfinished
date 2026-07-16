package java_programs;
import java.util.*;

public class GCD {

    public static int gcd(int a, int b) {
        // Ensure non-negative result by using absolute values
        a = Math.abs(a);
        b = Math.abs(b);
        
        // Euclidean algorithm: gcd(a, b) = gcd(b, a % b)
        if (b == 0) {
            return a;
        } else {
            return gcd(b, a % b);
        }
    }
}