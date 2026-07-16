package java_programs;
import java.util.*;

public class POWERSET {
    public static ArrayList<ArrayList> powerset(ArrayList arr) {
        if (!arr.isEmpty()) {
            Object first = arr.get(0);
            arr.remove(0);
            ArrayList rest = arr;
            ArrayList<ArrayList> rest_subsets = powerset(rest);

            ArrayList<ArrayList> output = new ArrayList<ArrayList>();
            // Add all subsets without the first element
            output.addAll(rest_subsets);
            // Create new subsets by adding the first element to each existing subset
            for (ArrayList subset : rest_subsets) {
                ArrayList newSubset = new ArrayList();
                newSubset.add(first);
                newSubset.addAll(subset);
                output.add(newSubset);
            }

            return output;
        } else {
            ArrayList empty_set = new ArrayList<ArrayList>();
            empty_set.add(new ArrayList());
            return empty_set;
        }
    }
}