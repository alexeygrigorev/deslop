## Reading List: Linear Algebra

If you're new to linear algebra, I suggest reading the wiki's six matrix articles in this order. They start with multiplication, continue with the SVD, the outer product and the Gram matrix, and end with linear independence.

1. [Matrix Multiplication](Matrix_Multiplication) shows how to compute the product of two matrices one entry at a time. The article has the rules of the product and its properties. There's also an interactive stepper that walks through the product.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication) covers the product of two matrices in full, on its own page.
3. [Singular Value Decomposition](Singular_Value_Decomposition) covers the SVD factorisation $A = U \Sigma V^T$ and rank-1 approximation. You can also follow a worked example in Python and see how the reconstruction check is done.
4. [Outer Product](Outer_Product) shows how to get a matrix $A = \mathbf u \mathbf v^T$ by multiplying every entry of $\mathbf u$ with every entry of $\mathbf v$, so $a_{ij} = u_i v_j$. We can use outer products as rank-1 building blocks.
5. [Gram Matrices](Gram_Matrices) introduces the Gram matrix $G = A^T A$ of a set of vectors. In this article you'll see that $G$ is symmetric and positive definite, and how we can relate it to the SVD.
6. [Linear Independence](Linear_Independence) is about independent sets of vectors. A set is independent when the only combination of its vectors that equals zero is the trivial one. You'll also find the matrix form there, together with the relationship between independence and rank.
