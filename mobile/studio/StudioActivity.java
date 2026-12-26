package com.example.expense_mobile;

import android.app.Activity;
import android.app.AlertDialog;
import android.os.Bundle;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;

public final class StudioActivity extends Activity {
    private static final String STUDIO = "http://127.0.0.1:8544/";

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        WebView view = new WebView(this);
        setContentView(view);
        view.getSettings().setJavaScriptEnabled(true);
        view.getSettings().setDomStorageEnabled(true);
        view.getSettings().setAllowFileAccess(false);
        view.getSettings().setAllowContentAccess(false);
        view.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView browser, WebResourceRequest request) {
                return !request.getUrl().toString().startsWith(STUDIO);
            }

            @Override public void onReceivedError(WebView browser, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    new AlertDialog.Builder(StudioActivity.this)
                        .setTitle("Connect to Violet")
                        .setMessage("Start the expense server on your computer, connect Android with USB debugging, and run adb reverse tcp:8544 tcp:8544.")
                        .setPositiveButton("Retry", (dialog, button) -> browser.loadUrl(STUDIO))
                        .setNegativeButton("Close", (dialog, button) -> finish()).show();
                }
            }
        });
        view.loadUrl(STUDIO);
    }
}
