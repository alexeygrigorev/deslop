## Reading List: Linear Algebra

I put six matrix articles from the wiki in the order I'd suggest for someone who is new to linear algebra. They start with multiplication, continue with the SVD, the outer product and the Gram matrix, and end with linear independence.

1. [Matrix Multiplication](Matrix_Multiplication) is where you can see how each entry in the product of two matrices is computed and which rules and properties the product has. There's also an interactive stepper that walks through the product.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication) covers the product of two matrices in full, on its own page.
3. [Singular Value Decomposition](Singular_Value_Decomposition) covers the SVD factorisation $A = U \Sigma V^T$ and rank-1 approximation. You can follow the worked example in Python there and see how the reconstruction check is done.
4. [Outer Product](Outer_Product) explains how we get a matrix from two vectors when we compute $A = \mathbf u \mathbf v^T$. To get each entry, we multiply a pair of their elements, $a_{ij} = u_i v_j$. The result has rank 1 and we use such matrices as building blocks.
5. [Gram Matrices](Gram_Matrices) introduces the Gram matrix $G = A^T A$ of a set of vectors. The article shows that this matrix is symmetric and positive definite, and then it covers the relationship between the Gram matrix and the SVD.
6. [Linear Independence](Linear_Independence) explains when we can call a set of vectors independent. It's when the only combination of them that equals zero is the trivial one. Then it rewrites this definition in matrix form and explains the relationship between independence and rank.
