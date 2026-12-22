FlickDrop - Build the Android APK
================================

Your project already includes a GitHub Actions workflow at:
  .github/workflows/apk.yml

EASIEST METHOD: BUILD ON GITHUB
1. Sign in to GitHub and create a new repository (Public or Private).
2. Extract this ZIP on your computer.
3. Upload/push all files and folders inside the extracted FlickDrop project
   to the repository. Keep the .github/workflows/apk.yml file in place.
4. Open the repository on GitHub and select the Actions tab.
5. Select the workflow named "Build apps".
6. Click "Run workflow" (or push a commit to trigger it automatically).
7. Wait for the APK job to finish successfully.
8. Open the completed workflow run. Under Artifacts, download "FlickDrop-apk".
9. Extract the downloaded artifact ZIP. It contains app-debug.apk.
10. Copy app-debug.apk to your Android phone and install it. If prompted,
    allow installation from that file manager/browser.

BUILD LOCALLY WITH ANDROID STUDIO
1. Install Android Studio with Android SDK Platform 35 and JDK 17.
2. Extract this project ZIP.
3. In Android Studio, choose Open and select the extracted project folder
   (the folder containing settings.gradle).
4. Let Gradle sync, then choose Build > Build Bundle(s) / APK(s) > Build APK(s).
5. The debug APK is normally at:
   app/build/outputs/apk/debug/app-debug.apk

PROJECT NOTES
- Android application ID: com.anshul.flickdrop
- Minimum Android version: Android 10 (API 29)
- Version: 1.0 (versionCode 1)
- The workflow also builds a Windows installer in a separate job.
- The workflow's APK is a debug APK, suitable for testing and direct installation.
  For Play Store publishing, create a signed release build in Android Studio.
