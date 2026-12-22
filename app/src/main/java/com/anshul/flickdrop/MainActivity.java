package com.anshul.flickdrop;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.ContentValues;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.webkit.*;
import android.widget.Toast;

public class MainActivity extends Activity {
    private static final String START = "file:///android_asset/start.html";
    private WebView web;
    private ValueCallback<Uri[]> chooser;
    private Uri photo;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        setContentView(web);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);

        web.setWebViewClient(new WebViewClient() {
            @Override public void onPageFinished(WebView v, String url) {
                if (url.startsWith("http://") && url.contains("/phone?k="))
                    getPreferences(MODE_PRIVATE).edit().putString("url", url).apply();
            }
            @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame()) v.loadUrl(START);
            }
            @Override public void onReceivedHttpError(WebView v, WebResourceRequest r, WebResourceResponse e) {
                if (r.isForMainFrame()) v.loadUrl(START);   // old key after a laptop restart
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (chooser != null) chooser.onReceiveValue(null);
                chooser = cb;
                photo = null;
                try {
                    Intent i;
                    if (p.isCaptureEnabled()) {
                        ContentValues cv = new ContentValues();
                        cv.put(MediaStore.Images.Media.DISPLAY_NAME, "flickdrop-qr.jpg");
                        cv.put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
                        photo = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, cv);
                        i = new Intent(MediaStore.ACTION_IMAGE_CAPTURE).putExtra(MediaStore.EXTRA_OUTPUT, photo);
                    } else {
                        i = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE)
                                .setType("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                    }
                    startActivityForResult(i, 1);
                } catch (Exception e) {
                    chooser = null;
                    return false;
                }
                return true;
            }
        });

        web.setDownloadListener((url, agent, disposition, type, length) -> {
            String name = URLUtil.guessFileName(url, disposition, type);
            int at = disposition == null ? -1 : disposition.indexOf("UTF-8''");
            if (at >= 0) name = Uri.decode(disposition.substring(at + 7)).replace('/', '_');
            DownloadManager.Request r = new DownloadManager.Request(Uri.parse(url))
                    .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                    .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, name);
            getSystemService(DownloadManager.class).enqueue(r);
            Toast.makeText(this, "Saving to Downloads", Toast.LENGTH_SHORT).show();
        });

        web.loadUrl(getPreferences(MODE_PRIVATE).getString("url", START));
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        if (chooser == null) return;
        Uri[] out = null;
        if (result == RESULT_OK) {
            if (photo != null) out = new Uri[]{photo};
            else if (data != null && data.getClipData() != null) {
                out = new Uri[data.getClipData().getItemCount()];
                for (int i = 0; i < out.length; i++) out[i] = data.getClipData().getItemAt(i).getUri();
            } else if (data != null && data.getData() != null) out = new Uri[]{data.getData()};
        } else if (photo != null) getContentResolver().delete(photo, null, null);
        chooser.onReceiveValue(out);
        chooser = null;
    }
}
