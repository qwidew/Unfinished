package java_programs;

public static int gcd(int a, int b) {
    a = Math.abs(a);
    b = Math.abs(b);
    if (b == 0) {
        return a;
    } else {
        return gcd(b, a % b);
    }
}