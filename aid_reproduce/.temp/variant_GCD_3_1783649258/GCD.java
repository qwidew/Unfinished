package java_programs;
import java.util.*;

/*
 * To change this template, choose Tools | Templates
 * and open the template in the editor.
 */

/**
 *
 * @author derricklin
 */
public class GCD {

    public static int gcd(int a, int b) {
        // Ensure non-negative result by taking absolute values
        a = Math.abs(a);
        b = Math.abs(b);
        if (b == 0) {
            return a;
        } else {
            // Correct Euclidean algorithm: gcd(a, b) = gcd(b, a % b)
            return gcd(b, a % b);
        }
    }
}