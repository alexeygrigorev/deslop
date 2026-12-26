## Reading List: Linear Algebra

Six pages, read in order. You start by multiplying two matrices and finish with the SVD. For the SVD you see what the factorisation is and how the rank-1 approximations work, and then you check in Python that the reconstruction matches. If you know school algebra, you can follow all of it, but for the SVD example you also need a little Python.

1. [Matrix Multiplication](Matrix_Multiplication): here you learn how to get each entry when you multiply two matrices. Then you compute a full product yourself with the interactive stepper.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication): the same product as a formula, $c_{ij} = \sum_k a_{ik} b_{kj}$, computed five ways: row by column, a column at a time, a row at a time, as a sum of outer products and in blocks. The page also lists the properties. It says that matrix multiplication is associative and distributive, and that in general you can't swap the two matrices because the product isn't commutative.
3. [Singular Value Decomposition](Singular_Value_Decomposition): here you factorise $A$ as $A = U \Sigma V^T$ and then use the rank-1 terms to get an approximation of $A$. There's also a Python example that checks the reconstruction of $A$.
4. [Outer Product](Outer_Product): the rank-1 terms from the SVD page. $A = \mathbf u \mathbf v^T$ means that we get each entry by multiplying one element of $\mathbf u$ by one element of $\mathbf v$, so $a_{ij} = u_i v_j$.
5. [Gram Matrices](Gram_Matrices): $G = A^T A$ collects the dot products of a set of vectors. This matrix is symmetric and positive definite. If we take the square roots of its eigenvalues, we get the singular values of $A$.
6. [Linear Independence](Linear_Independence): we call a set of vectors independent if the only combination of them that adds up to zero is the trivial one. If we put the vectors in a matrix as columns, they're independent exactly when its rank equals the number of vectors.
