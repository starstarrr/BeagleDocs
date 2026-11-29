# PaperTrail landing copy

Voice card: plain, specific, student-facing; category first; numbers with units; no metaphors.

## Nav
Product · Conflicts · Agent · Security · Questions · Sign in · Try the live demo

## Hero
# Deadline tracker for students
Reads PDFs, Word files, emails and phone photos up to 20 MB, and lists every deadline with the sentence it came from.
Try the live demo · or create an account

## Every deadline links to its sentence.
Click a deadline and the document opens at the line that set it.

## Statement
PaperTrail reads a professor's email and a scholarship guide side by side, sees that a three-week reference letter cannot meet a 16-day deadline, and tells you today.

## Finds deadlines that cannot all be met.
A requirement in one document often feeds a deadline in another. A planning engine written in C++ works out the latest day each step can start.

## An agent that prepares the next step.
You approve anything that leaves PaperTrail.

### Plans your next two weeks
It ranks what to start first from your deadlines, their dependencies and the work each one needs.

### Drafts the email for you
Ask for a reference letter request and it writes the draft for you to check and send.

### Adds deadlines to your calendar
Approve the export and every deadline lands in your calendar with a three-day reminder.

## Your documents stay in your workspace.

### Quotes are checked against your file
A deadline is saved only when its quote appears in the document it came from.

### Workspaces are walled off
The database itself refuses rows from another workspace, even to a faulty query.

### Nothing is sent without you
Approved emails open as drafts in your own mail app; the server sends nothing.

### Export or delete at any time
Download everything as one file, or delete your account and its stored files.

## Questions

### Which files can it read?
PDF, Word, email, web pages, text and Markdown files up to 20 MB, plus photos and scans when text recognition is switched on.

### Does it send my documents to an AI model?
Only when a model is configured. This site uses Cloudflare Workers AI to read uploads, answer questions and translate, and Azure AI Document Intelligence to read photos and scans. The demo’s sample files are read by PaperTrail’s own rules. Without a model, PaperTrail runs on those rules and stays offline.

### Can I share a workspace?
Yes. Add someone by email as an editor, who can upload and approve, or as a viewer, who can read and ask questions.

### What is in the demo?
A sample semester for a student named Alex: seven documents, including a scholarship guide, a co-op offer and a tuition statement. It is deleted after 24 hours.

## Close
Try it on a sample semester.
Try the live demo
