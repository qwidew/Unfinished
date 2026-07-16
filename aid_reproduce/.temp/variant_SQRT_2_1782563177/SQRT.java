package java_programs;
import java.util.*;

public class SQRT {
    public static double sqrt(double x, double epsilon) {
        // Handle edge case: if x is 0, return 0 directly to avoid division by zero
        if (x == 0) {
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