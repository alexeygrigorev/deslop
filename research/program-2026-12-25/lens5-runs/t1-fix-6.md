## Reading List: Linear Algebra

If you haven't studied linear algebra before, I suggest reading the wiki's six matrix articles in the order below. They start with multiplication, continue with the SVD, the outer product and the Gram matrix, and end with linear independence.

1. [Matrix Multiplication](Matrix_Multiplication) shows how we compute each entry when we multiply two matrices. The rules of the product and its properties are in the same article. There's also an interactive stepper that walks through the product.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication) covers the product of two matrices in full, on its own page.
3. [Singular Value Decomposition](Singular_Value_Decomposition) covers the SVD factorisation $A = U \Sigma V^T$ and rank-1 approximation. The article works through an example in Python too, and the reconstruction check is part of it.
4. [Outer Product](Outer_Product) shows how to build a matrix from two vectors, $A = \mathbf u \mathbf v^T$. To get the entry $a_{ij} = u_i v_j$, we multiply one element of $\mathbf u$ by one element of $\mathbf v$. We use outer products as rank-1 building blocks.
5. [Gram Matrices](Gram_Matrices) introduces the Gram matrix $G = A^T A$ of a set of vectors. It's symmetric and positive definite, and it's connected to the SVD.
6. [Linear Independence](Linear_Independence) is about sets of vectors where the only combination that adds up to zero is the trivial one. We call such a set independent. You can also see there how to write this condition in matrix form and what independence has to do with rank.
