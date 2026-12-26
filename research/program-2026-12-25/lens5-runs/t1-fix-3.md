## Reading List: Linear Algebra

If you haven't studied linear algebra before, I suggest going through the wiki's six matrix articles in the order I list them below. They start with multiplication, continue with the SVD, the outer product and the Gram matrix, and end with linear independence.

1. [Matrix Multiplication](Matrix_Multiplication) explains how to multiply two matrices entry by entry, with the rules of the product and its properties. There's also an interactive stepper that walks through the product.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication) covers the product of two matrices in full, on its own page.
3. [Singular Value Decomposition](Singular_Value_Decomposition) covers the SVD factorisation $A = U \Sigma V^T$ and rank-1 approximation. You can also follow a worked example in Python, where we check the reconstruction.
4. [Outer Product](Outer_Product) shows how we get a matrix $A = \mathbf u \mathbf v^T$ from two vectors. To get the entry $a_{ij}$, we take element $i$ of $\mathbf u$ and multiply it by element $j$ of $\mathbf v$, which gives us $a_{ij} = u_i v_j$. We do this for every pair of elements. These matrices have rank 1 and we use them as building blocks.
5. [Gram Matrices](Gram_Matrices) introduces the Gram matrix $G = A^T A$ of a set of vectors. This matrix is symmetric and positive definite. The article also covers how we can relate it to the SVD.
6. [Linear Independence](Linear_Independence) explains what it means for a set of vectors to be independent. If the only way to combine them and get zero is the trivial combination, they're independent. The article then writes the same definition in matrix form and connects independence to rank.
