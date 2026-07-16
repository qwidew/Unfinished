package java_programs;
import java.util.*;

public class POWERSET {
    public static ArrayList<ArrayList> powerset(ArrayList arr) {
        if (!arr.isEmpty()) {
            Object first = arr.get(0);
            arr.remove(0);
            ArrayList rest = arr;
            ArrayList<ArrayList> rest_subsets = powerset(rest);

            ArrayList<ArrayList> output = new ArrayList<ArrayList>(100);
            // Add subsets without first element
            output.addAll(rest_subsets);
            // For each subset, create a new one with first element added
            for (ArrayList subset : rest_subsets) {
                ArrayList new_subset = new ArrayList();
                new_subset.add(first);
                new_subset.addAll(subset);
                output.add(new_subset);
            }
            return output;
        } else {
            ArrayList empty_set = new ArrayList<ArrayList>();
            empty_set.add(new ArrayList());
            return empty_set;
        }
    }
}