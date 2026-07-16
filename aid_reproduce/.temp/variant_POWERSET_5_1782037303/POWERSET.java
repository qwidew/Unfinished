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
public class POWERSET {
    public static ArrayList<ArrayList> powerset(ArrayList arr) {
        if (!arr.isEmpty()) {
            Object first = arr.get(0);
            ArrayList rest = new ArrayList(arr.subList(1, arr.size())); // Create copy for recursion
            ArrayList<ArrayList> rest_subsets = powerset(rest);

            ArrayList<ArrayList> output = new ArrayList<ArrayList>();
            // Add subsets without first element
            output.addAll(rest_subsets);
            // Add subsets with first element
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