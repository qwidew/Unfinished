package java_programs;

/**
 * The `bitcount` method calculates the number of set bits (1s) in the binary representation of an integer input `n`.
 * It initializes a counter to zero and iteratively clears the least significant set bit in `n` using the operation
 * `n = (n & (n - 1))`, incrementing the counter each time until `n` becomes zero. This approach efficiently counts
 * set bits by leveraging bitwise operations, with each iteration removing one set bit. The method handles all integer
 * values, including zero (returning 0) and negative numbers (counting set bits in their two's complement representation),
 * and returns the total...
 */
public class BITCOUNT {
    public static int bitcount(int n) {
        int count = 0;
        while (n != 0) {
            n = (n & (n - 1));
            count++;
        }
        return count;
    }
}