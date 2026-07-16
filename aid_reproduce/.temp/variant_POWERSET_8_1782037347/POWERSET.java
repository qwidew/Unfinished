package java_programs;
import java.util.*;

public class POWERSET {
    public static ArrayList<ArrayList> powerset(ArrayList arr) {
        if (arr.isEmpty()) {
            ArrayList<ArrayList> result = new ArrayList<>();
            result.add(new ArrayList<>());
            return result;
        }
        // Extract first element without mutating the original list
        Object first = arr.get(0);
        ArrayList rest = new ArrayList(arr.subList(1, arr.size()));
        ArrayList<ArrayList> restSubsets = powerset(rest);
        ArrayList<ArrayList> output = new ArrayList<>();
        for (ArrayList subset : restSubsets) {
            // Add the subset without the first element
            output.add(new ArrayList(subset));
            // Add the subset with the first element prepended
            ArrayList withFirst = new ArrayList();
            withFirst.add(first);
            withFirst.addAll(subset);
            output.add(withFirst);
        }
        return output;
    }
}