# What is it?
This is a repository for the apps that download and install my own personally maintaned Steam grid for my Steam library.

# How it works
1. It downloads the grid in a `.zip` archive from my own server
2. Extracts the archive in the correct directory

# How to use Linux build
To use the Linux build you will need make it executable using this command on the terminal in the same dirctory as the file
```bash
chmod +x ./Install.Grid
```
~~Although using the Linux native build _**is not necessary**_ because both versions are the same but for different systems. You can just run the Windows build through Wine and it will work fine.~~
OS detection has beem added on [v2.2](https://github.com/not-panso/steam-grid/releases/tag/2.2) so using the Windows build is still a thing it will be a lot easier to install the grid using the Linux native build.

# AI use
I want to be transparent. AI was used in the development of the app. The only part that was **100%** AI written is the `Worker` class and the comments in the `Install Grid.py`. The rest of the app is written by me.

Re-writing the worker manually is on my roadmap, although the comments in the code won't be re-written.
