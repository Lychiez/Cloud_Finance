Copyright Alex Ly 2026

Cloud_Finance - README
Features:
    * Live Status Bar Clock — Displays the current system time in the status bar, updating automatically every second.
    * Click-to-Start Countdown Timer — Clicking the clock prompts for a duration in hours, minutes, and seconds, then counts down in place of the clock.
    * Persistent timer defaults — The last-used timer duration is saved via VS Code's globalState and pre-filled the next time you set a timer, even after restarting VS Code.
    * Unmissable Completion Alert — When the timer finishes, a modal dialog box appears in the center of the screen and must be dismissed before you can continue working.
    * Audio Notification — a sound plays automatically when the timer completes, in addition to the modal dialog.
    * Cancel-in-Progress Option — Clicking the clock while a timer is running offers the option to cancel it early instead of starting a new one.
Release Notes
    1.0.0: Initial release of status-bar-clock extension.
Known Issues
Due to using esbuild.js there are times when a race condition occurs when using F5 key to compile and run, which triggers a preLaunchTask that starts esbuild.js in watch mode. VS Code is supposed to wait until that task reports "ready" before launching the Extension Development Host. But esbuild's watch mode sometimes reports its problem-matcher pattern late (or the debugger attaches slightly before the first bundle write finishes), so the host window launches against a not-yet-ready or empty out/extension.js, fails to find the activate() function properly, and closes. To avoid this just wait 3 seconds before pressing F5 to compile and run again.
Requirements
To compile and run this extension, you need:
Node.js (includes npm)
Visual Studio Code
Project dependencies installed via npm install (includes esbuild, used to bundle the TypeScript into out/extension.js)
The extension makes use of Microsoft PowerShell hiding in the background to play audio, therefore in order to hear audio play you should use this extension on Window machines and may not work correctly on other machines.
Credits & Acknowledgments
Code Scaffolding
https://yeoman.io/ https://nodejs.org/en https://www.npmjs.com/package/generator-code

An additional requirement of using the "yo code" terminal command to create scaffolding from yeoman.io required this js bundler esbuild.js - 
TypeScript Learning Help
https://www.typescriptlang.org/docs/handbook/typescript-in-5-minutes-oop.html https://www.tutorialspoint.com/typescript/index.htm

VS Code Extension Help
https://code.visualstudio.com/api/get-started/your-first-extension

Microsoft PowerShell Help
https://learn.microsoft.com/powershell/ — official Microsoft PowerShell documentation, used for the Add-Type / System.Windows.Media.MediaPlayer approach to playing audio in the background. https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/add-type?view=powershell-7.6

VS Code Extensions Used For Testing
For checking the extension being used ms-vscode.extension-test-runner

Code analysis tool for JavaScript/TypeScript dbaeumer.vscode-eslint

Asset Credits
"Mission Complete" Audio: Sourced from the video game Metal Slug (1996), developed and published by SNK Corporation. Used as a soundbyte for the program extension.
Icon Credits
Status bar icons ($(clock), $(watch)): Sourced from VS Code's built-in Codicons icon font, © Microsoft Corporation, used under the MIT License. See https://microsoft.github.io/vscode-codicons/dist/codicon.html for the full icon set.
Educational Disclaimer
This project was developed strictly for educational and classroom purposes as part of a school assignment. All copyrighted assets (including audio clips, images, or trademarks) belong to their respective owners. No copyright infringement is intended, and this project is not monetized or intended for commercial distribution under Fair Use guidelines.