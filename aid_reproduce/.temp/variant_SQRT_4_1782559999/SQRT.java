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
public class SQRT {
    public static double sqrt(double x, double epsilon) {
        // Handle edge case where x is 0 to avoid division by zero
        if (x == 0) {
            return 0.0;
        }
        double approx = x / 2.0;
        // The condition should check the difference between approx^2 and x, not x and approx
        while (Math.abs(x - approx * approx) > epsilon) {
            approx = 0.5 * (approx + x / approx);
        }
        return approx;
    }
}