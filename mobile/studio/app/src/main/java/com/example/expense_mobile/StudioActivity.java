package com.example.expense_mobile;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.JavascriptInterface;
import android.widget.Toast;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;

public final class StudioActivity extends Activity {
    private static final String STUDIO = "http://127.0.0.1:8544/";
    private static final int MICROPHONE = 1, OPEN_CSV = 2, SAVE_CSV = 3;
    private WebView view;
    private PermissionRequest pendingMic;
    private boolean askingMic;
    private ValueCallback<Uri[]> pendingFile;
    private String pendingCsv;

    private static boolean trusted(Uri uri) {
        return uri != null && "http".equals(uri.getScheme()) && "127.0.0.1".equals(uri.getHost())
                && uri.getPort() == 8544;
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        view = new WebView(this);
        setContentView(view);
        view.getSettings().setJavaScriptEnabled(true);
        view.getSettings().setDomStorageEnabled(true);
        view.getSettings().setAllowFileAccess(false);
        view.getSettings().setAllowContentAccess(false);
        view.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView browser, WebResourceRequest request) {
                return !trusted(request.getUrl());
            }

            @Override public void onReceivedError(WebView browser, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    new AlertDialog.Builder(StudioActivity.this)
                        .setTitle("Connect to Violet")
                        .setMessage("Start the studio on your computer and run adb reverse tcp:8544 tcp:8544 for this device.")
                        .setPositiveButton("Retry", (dialog, button) -> browser.loadUrl(STUDIO))
                        .setNegativeButton("Close", (dialog, button) -> finish()).show();
                }
            }
        });
        view.setWebChromeClient(new WebChromeClient() {
            @Override public void onPermissionRequest(PermissionRequest request) {
                if (!trusted(request.getOrigin()) || askingMic ||
                        !Arrays.asList(request.getResources()).contains(PermissionRequest.RESOURCE_AUDIO_CAPTURE)) {
                    request.deny();
                } else if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                    grantMic(request);
                } else {
                    pendingMic = request;
                    askingMic = true;
                    requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, MICROPHONE);
                }
            }

            @Override public void onPermissionRequestCanceled(PermissionRequest request) {
                if (pendingMic == request) pendingMic = null;
            }

            @Override public boolean onShowFileChooser(WebView browser, ValueCallback<Uri[]> callback,
                                                       FileChooserParams params) {
                if (pendingFile != null) pendingFile.onReceiveValue(null);
                pendingFile = callback;
                Intent open = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                        .setType("*/*");
                try {
                    startActivityForResult(open, OPEN_CSV);
                } catch (ActivityNotFoundException unavailable) {
                    pendingFile.onReceiveValue(null);
                    pendingFile = null;
                    message("Enable a document picker to open CSV files.");
                }
                return true;
            }
        });
        view.addJavascriptInterface(new CsvExport(), "VioletAndroid");
        view.loadUrl(STUDIO);
    }

    private void grantMic(PermissionRequest request) {
        request.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
    }

    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        if (code != MICROPHONE) return;
        askingMic = false;
        if (pendingMic == null) return;
        if (results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED) grantMic(pendingMic);
        else pendingMic.deny();
        pendingMic = null;
    }

    // The system picker requires the user to confirm a destination for every export.
    private final class CsvExport {
        @JavascriptInterface public void saveCsv(String name, String csv) {
            runOnUiThread(() -> {
                if (pendingCsv != null || isFinishing()) return;
                pendingCsv = csv;
                Intent save = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                        .setType("text/csv").putExtra(Intent.EXTRA_TITLE, name);
                try {
                    startActivityForResult(save, SAVE_CSV);
                } catch (ActivityNotFoundException unavailable) {
                    pendingCsv = null;
                    message("Enable a document picker to save the CSV.");
                }
            });
        }
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        Uri uri = result == RESULT_OK && data != null ? data.getData() : null;
        if (code == OPEN_CSV && pendingFile != null) {
            pendingFile.onReceiveValue(uri == null ? null : new Uri[]{uri});
            pendingFile = null;
        } else if (code == SAVE_CSV) {
            String csv = pendingCsv;
            pendingCsv = null;
            if (uri == null || csv == null) return;
            new Thread(() -> {
                try (OutputStream stream = getContentResolver().openOutputStream(uri, "wt")) {
                    if (stream == null) throw new IOException();
                    stream.write(csv.getBytes(StandardCharsets.UTF_8));
                } catch (IOException | SecurityException error) {
                    runOnUiThread(() -> message("Could not save the CSV. Tap Download to retry."));
                }
            }).start();
        }
    }

    private void message(String text) {
        Toast.makeText(this, text, Toast.LENGTH_LONG).show();
    }

    @Override public void onBackPressed() {
        if (view.canGoBack()) view.goBack();
        else super.onBackPressed();
    }
}
