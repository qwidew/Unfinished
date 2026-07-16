package java_programs;
import java.util.*;

public class GCD {

    public static int gcd(int a, int b) {
        // Ensure non-negative inputs to guarantee a non-negative result
        a = Math.abs(a);
        b = Math.abs(b);
        if (b == 0) {
            return a;
        } else {
            return gcd(b, a % b);
        }
    }
}