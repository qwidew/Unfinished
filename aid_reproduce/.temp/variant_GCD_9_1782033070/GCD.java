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
        // Handle negative numbers by taking absolute values
        a = Math.abs(a);
        b = Math.abs(b);
        
        // Base case: if b is 0, return a
        if (b == 0) {
            return a;
        } else {
            // Recursive case: gcd(b, a % b)
            return gcd(b, a % b);
        }
    }
}