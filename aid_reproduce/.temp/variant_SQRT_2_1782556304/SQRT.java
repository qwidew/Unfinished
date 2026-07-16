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
        // Handle edge case: x is 0 or negative
        if (x <= 0) {
            return 0;
        }
        double approx = x / 2d;
        // The condition should check the difference between approx^2 and x, not x and approx
        while (Math.abs(approx * approx - x) > epsilon) {
            approx = 0.5d * (approx + x / approx);
        }
        return approx;
    }
}