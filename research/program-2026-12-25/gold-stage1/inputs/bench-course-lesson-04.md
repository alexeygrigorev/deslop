Genre: course-lesson
Topic: Binary search
Prompt: Write a course lesson explaining the binary search algorithm.

In this lesson, we will study binary search, an efficient algorithm for finding a target value within a sorted array. Binary search is a fundamental algorithm in computer science, and understanding it will strengthen your ability to think about efficiency and problem-solving in general.

The algorithm works by repeatedly dividing the search interval in half. It begins by examining the middle element of the array. If that element equals the target, the search is complete. If the target is smaller, the algorithm continues searching in the left half; if it is larger, it searches the right half. This process repeats until the target is found or the interval becomes empty.

The key requirement is that the array must be sorted. In exchange for this requirement, binary search offers remarkable efficiency: it can search an array of one million elements in at most twenty comparisons, because each step eliminates half of the remaining elements. Its time complexity is O(log n), which grows very slowly as the input increases.

Binary search appears in many practical contexts, from looking up words in a dictionary to debugging with version control. As an exercise, try implementing the algorithm in your preferred programming language, and test it carefully on edge cases such as empty arrays and targets that are not present.
