## Reading List: Linear Algebra

What follows is six pages, in the order to read them. You start by multiplying two matrices and finish with the SVD. The SVD pages show the factorisation and the rank-1 approximations. A Python example checks the reconstruction. If you know school algebra, you can follow all of it, but for the SVD example you also need a little Python.

1. [Matrix Multiplication](Matrix_Multiplication): how a single entry of the product comes about when two matrices are multiplied. Then you compute a full product yourself with the interactive stepper.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication): $c_{ij} = \sum_k a_{ik} b_{kj}$ is the product written as a formula. Five ways to compute it follow. Row by column. A column at a time. A row at a time. As a sum of outer products. In blocks. The page also lists the properties. It says that matrix multiplication is associative and distributive, and that in general you can't swap the two matrices because the product isn't commutative.
3. [Singular Value Decomposition](Singular_Value_Decomposition): here you factorise $A$ as $A = U \Sigma V^T$ and then use the rank-1 terms to get an approximation of $A$. There's also a Python example that checks the reconstruction of $A$.
4. [Outer Product](Outer_Product): the rank-1 terms from the SVD page. One element of $\mathbf u$, one of $\mathbf v$, multiplied: $a_{ij} = u_i v_j$. That is all $A = \mathbf u \mathbf v^T$ says.
5. [Gram Matrices](Gram_Matrices): $G = A^T A$ collects the dot products of a set of vectors. This matrix is symmetric and positive definite. If we take the square roots of its eigenvalues, we get the singular values of $A$.
6. [Linear Independence](Linear_Independence): independence means this: combine the vectors any way you like, and zero comes out only for the trivial combination. If we put the vectors in a matrix as columns, they're independent exactly when its rank equals the number of vectors.
