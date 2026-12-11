I built a small replacement for Slido for our live events at DataTalksClub.

The first version had to work for two people. An attendee opens a link, asks a question and votes on other questions. The host opens the same room in presentation mode and sees which questions have the most votes.

For a project like this, I give the coding agent one piece at a time. First it has to get an attendee's question from the form into the room. Then I can check voting with two browser sessions. Once those work, I can ask it for the host view. Then I check that I can use it during a live stream.

Building it piece by piece gives me a test I can run against the deployed app. I open the public room from another browser, ask a question and check what the host sees.

We now use DataQnA for courses, webinars and podcasts. For a course, we keep one room open from the first Q&A through office hours. Learners can bookmark the link and use it again next week.

The code is here if you want to see how it works: https://github.com/DataTalksClub/dataqna
