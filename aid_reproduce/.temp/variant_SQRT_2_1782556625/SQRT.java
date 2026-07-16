package java_programs;
import java.util.*;

public class SQRT {
    public static double sqrt(double x, double epsilon) {
        if (x < 0) {
            throw new IllegalArgumentException("Cannot compute square root of negative number");
        }
        if (x == 0) {
            return 0;
        }
        double approx = x / 2d;
        while (Math.abs(x - approx * approx) > epsilon) {
            approx = 0.5d * (approx + x / approx);
        }
        return approx;
    }
}