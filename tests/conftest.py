"""Shared fixtures and algorithmic test examples for JOVAC Studio."""

import pytest

from backend.app import create_app


@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


BINARY_SEARCH_PY = """\
def binary_search(nums, target):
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
"""

RECURSIVE_FACTORIAL_PY = """\
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)
"""

TREE_TRAVERSAL_PY = """\
def inorder(node, result):
    if node is None:
        return
    inorder(node.left, result)
    result.append(node.val)
    inorder(node.right, result)
"""

BACKTRACKING_PY = """\
def subsets(nums):
    res = []
    path = []

    def backtrack(start):
        res.append(path[:])
        for i in range(start, len(nums)):
            path.append(nums[i])
            backtrack(i + 1)
            path.pop()

    backtrack(0)
    return res
"""

BIT_MANIPULATION_PY = """\
def count_bits(n):
    count = 0
    while n > 0:
        n &= (n - 1)
        count += 1
    return count
"""

DP_PY = """\
def fib_dp(n, memo=None):
    if memo is None:
        memo = {}
    if n <= 1:
        return n
    if n in memo:
        return memo[n]
    memo[n] = fib_dp(n - 1, memo) + fib_dp(n - 2, memo)
    return memo[n]
"""

OOP_PYTHON = """\
class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.store = {}

    def get(self, key):
        if key not in self.store:
            return -1
        return self.store[key]

    def put(self, key, value):
        if len(self.store) >= self.capacity and key not in self.store:
            oldest = next(iter(self.store))
            del self.store[oldest]
        self.store[key] = value
"""

JAVA_CLASS = """\
public class BinaryTree {
    static class Node {
        int val;
        Node left;
        Node right;
    }

    public int maxDepth(Node root) {
        if (root == null) {
            return 0;
        }
        int leftDepth = maxDepth(root.left);
        int rightDepth = maxDepth(root.right);
        return 1 + Math.max(leftDepth, rightDepth);
    }
}
"""

C_FUNCTIONS = """\
#include <stdio.h>

int is_power_of_two(unsigned int n) {
    return n != 0 && (n & (n - 1)) == 0;
}

int binary_search_c(const int arr[], int size, int target) {
    int low = 0;
    int high = size - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (arr[mid] == target) {
            return mid;
        }
        if (arr[mid] < target) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }
    return -1;
}
"""

CPP_FUNCTIONS = """\
#include <vector>

class Solver {
public:
    void backtrack(const std::vector<int>& nums, int idx, std::vector<int>& cur, std::vector<std::vector<int>>& out) {
        out.push_back(cur);
        for (int i = idx; i < static_cast<int>(nums.size()); ++i) {
            cur.push_back(nums[i]);
            backtrack(nums, i + 1, cur, out);
            cur.pop_back();
        }
    }
};
"""

JS_FUNCTIONS = """\
function knapsack(weights, values, capacity) {
  const dp = new Array(capacity + 1).fill(0);
  for (let i = 0; i < weights.length; i++) {
    for (let w = capacity; w >= weights[i]; w--) {
      dp[w] = Math.max(dp[w], dp[w - weights[i]] + values[i]);
    }
  }
  return dp[capacity];
}
"""
