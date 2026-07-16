package java_programs;

public class SQRT {
    public static double sqrt(double x, double epsilon) {
        if (x < 0) {
            throw new IllegalArgumentException("Cannot compute square root of a negative number");
        }
        if (x == 0) {
            return 0;
        }
        double approx = x / 2.0;
        while (Math.abs(x - approx * approx) > epsilon) {
            approx = 0.5 * (approx + x / approx);
        }
        return approx;
    }
}