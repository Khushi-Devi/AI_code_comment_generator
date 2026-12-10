window.JOVAC_SAMPLES = [
  {
    filename: "binary_search.py",
    language: "python",
    code: `def binary_search(nums, target):
    left = 0
    right = len(nums) - 1

    while left <= right:
        mid = left + (right - left) // 2
        if nums[mid] == target:
            return mid
        elif nums[mid] < target:
            left = mid + 1
        else:
            right = mid - 1

    return -1
`
  },
  {
    filename: "tree_traversal.java",
    language: "java",
    code: `import java.util.ArrayList;
import java.util.List;

public class BinaryTreeTraversal {
    static class TreeNode {
        int val;
        TreeNode left;
        TreeNode right;

        TreeNode(int val) {
            this.val = val;
        }
    }

    public List<Integer> inorder(TreeNode root) {
        List<Integer> result = new ArrayList<>();
        traverse(root, result);
        return result;
    }

    private void traverse(TreeNode node, List<Integer> result) {
        if (node == null) {
            return;
        }
        traverse(node.left, result);
        result.add(node.val);
        traverse(node.right, result);
    }
}
`
  },
  {
    filename: "bit_ops.c",
    language: "c",
    code: `#include <stdio.h>

int count_set_bits(unsigned int n) {
    int count = 0;
    while (n > 0) {
        n &= (n - 1);
        count++;
    }
    return count;
}

int is_power_of_two(unsigned int n) {
    return n != 0 && (n & (n - 1)) == 0;
}
`
  },
  {
    filename: "backtracking.cpp",
    language: "cpp",
    code: `#include <vector>

class SubsetSolver {
public:
    void backtrack(const std::vector<int>& nums, int index, std::vector<int>& current, std::vector<std::vector<int>>& out) {
        out.push_back(current);
        for (int i = index; i < static_cast<int>(nums.size()); ++i) {
            current.push_back(nums[i]);
            backtrack(nums, i + 1, current, out);
            current.pop_back();
        }
    }
};
`
  },
  {
    filename: "knapsack_dp.js",
    language: "javascript",
    code: `function knapsack(weights, values, capacity) {
  const dp = new Array(capacity + 1).fill(0);

  for (let i = 0; i < weights.length; i++) {
    for (let w = capacity; w >= weights[i]; w--) {
      dp[w] = Math.max(dp[w], dp[w - weights[i]] + values[i]);
    }
  }

  return dp[capacity];
}
`
  }
];
