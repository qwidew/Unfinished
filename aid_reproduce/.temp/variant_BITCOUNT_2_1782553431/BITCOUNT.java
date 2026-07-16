package java_programs;

public class BITCOUNT {
    public static int bitcount(int n) {
        int count = 0;
        while (n != 0) {
            n = n & (n - 1); // clear the least significant set bit
            count++;
        }
        return count;
    }
}