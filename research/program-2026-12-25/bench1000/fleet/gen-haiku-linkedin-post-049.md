Model: claude-haiku-5-5
Genre: linkedin-post
Topic: how to test an image classifier on photographs taken through glass
Prompt: Write a LinkedIn post about how to test an image classifier on photographs taken through glass (120-350 words) Return only the finished text, with no draft introduction, word-count note, or commentary.

Most image classifiers look better in testing than they are, because the test photos are clean. Photos taken through a window, a shop display or a car windshield carry reflections, glare, dust and a color cast that clean sets never show.

Here is how I'd test a model for that.

1. Build a separate test set shot through glass. Use the same classes you care about, and shoot them under real conditions: different times of day, and both sides of the glass lit differently.

2. Tag each image with its glass condition as well as its class. Note clean, scratched, dirty, reflective and tinted glass. Then you can see which condition breaks the model, instead of only seeing that accuracy dropped.

3. Compare against the same scenes shot without glass. If you can photograph one object both ways, the difference isolates the effect of the glass from changes in camera or lighting.

4. Read the failures. Reflections often get taken for objects in the scene, and heavy glare can wash out the features the model relies on. Save the misclassified images and check them by hand before you change anything.

5. Test augmentation before you retrain. Add random reflections, blur and brightness shifts to the training data, then measure again on the glass set. Keep the glass test set out of training, or the numbers will look better than the model really is.

A clean validation split tells you the model works in the lab. Only a set shot through the real window tells you whether it works where you'll use it.
