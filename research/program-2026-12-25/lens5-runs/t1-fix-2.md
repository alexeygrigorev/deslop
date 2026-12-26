## Reading List: Linear Algebra

If you haven't studied linear algebra before, go through the wiki's six matrix articles below in the order I list them. They start with multiplication, continue with the SVD, the outer product and the Gram matrix, and end with linear independence.

1. [Matrix Multiplication](Matrix_Multiplication) describes the rules and properties of the matrix product and shows how to compute it entry by entry. There's also an interactive stepper that walks through the product.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication) covers the product of two matrices in full, on its own page.
3. [Singular Value Decomposition](Singular_Value_Decomposition) covers the SVD factorisation $A = U \Sigma V^T$ and rank-1 approximation. It also has a worked Python example that includes the reconstruction check.
4. [Outer Product](Outer_Product) shows how to multiply two vectors to get a matrix, $A = \mathbf u \mathbf v^T$. We take the pairwise products of their elements so each entry is $a_{ij} = u_i v_j$. The result has rank 1 and we use such matrices as building blocks for other matrices.
5. [Gram Matrices](Gram_Matrices) shows how we compute the Gram matrix $G = A^T A$ from a set of vectors. This matrix is symmetric and positive definite. The article also explains how the SVD relates to it.
6. [Linear Independence](Linear_Independence) explains when a set of vectors is independent, which is when the only combination of them that equals zero is the trivial one. After that the article writes this definition in matrix form and explains how independence is related to the rank.
