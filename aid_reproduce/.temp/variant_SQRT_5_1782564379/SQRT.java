package java_programs;

public class SQRT {
    public static double sqrt(double x, double epsilon) {
        // Handle edge case: if x is 0, square root is 0
        if (x == 0) {
            return 0;
        }
        double approx = x / 2.0;
        // The condition should check the difference between approx^2 and x, not x and approx
        while (Math.abs(x - approx * approx) > epsilon) {
            approx = 0.5 * (approx + x / approx);
        }
        return approx;
    }
}