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
        if (arr.isEmpty()) {
            ArrayList<ArrayList> empty_set = new ArrayList<ArrayList>();
            empty_set.add(new ArrayList());
            return empty_set;
        }
        Object first = arr.get(0);
        ArrayList rest = new ArrayList(arr.subList(1, arr.size()));
        ArrayList<ArrayList> rest_subsets = powerset(rest);
        ArrayList<ArrayList> output = new ArrayList<ArrayList>(rest_subsets);
        for (ArrayList subset : rest_subsets) {
            ArrayList new_subset = new ArrayList(subset);
            new_subset.add(0, first);
            output.add(new_subset);
        }
        return output;
    }
}