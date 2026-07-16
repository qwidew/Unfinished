package java_programs;
import java.util.*;

public class POWERSET {
    public static ArrayList<ArrayList> powerset(ArrayList arr) {
        if (!arr.isEmpty()) {
            Object first = arr.get(0);
            ArrayList rest = new ArrayList(arr.subList(1, arr.size())); // create a copy without modifying original
            ArrayList<ArrayList> rest_subsets = powerset(rest);

            ArrayList<ArrayList> output = new ArrayList<ArrayList>();
            // Add all subsets that do not include first element
            output.addAll(rest_subsets);
            // Add all subsets that include first element
            for (ArrayList subset : rest_subsets) {
                ArrayList new_subset = new ArrayList();
                new_subset.add(first);
                new_subset.addAll(subset);
                output.add(new_subset);
            }
            return output;
        } else {
            ArrayList<ArrayList> empty_set = new ArrayList<ArrayList>();
            empty_set.add(new ArrayList());
            return empty_set;
        }
    }
}