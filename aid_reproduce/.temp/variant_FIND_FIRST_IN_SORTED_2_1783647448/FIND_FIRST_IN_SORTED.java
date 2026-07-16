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
public class FIND_FIRST_IN_SORTED {

    public static int find_first_in_sorted(int[] arr, int x) {
        int lo = 0;
        int hi = arr.length - 1; // inclusive bounds

        while (lo <= hi) {
            int mid = lo + (hi - lo) / 2; // floor division, safe from overflow

            if (arr[mid] == x && (mid == 0 || arr[mid - 1] != x)) {
                return mid;
            } else if (arr[mid] >= x) {
                hi = mid - 1; // search left half, excluding mid
            } else {
                lo = mid + 1; // search right half, excluding mid
            }
        }

        return -1;
    }

}