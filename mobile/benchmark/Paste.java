package org.expense.probe;
import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;

public class Paste extends Activity {
    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if(focused) {
            getSystemService(ClipboardManager.class).setPrimaryClip(ClipData.newPlainText("benchmark",getIntent().getStringExtra("text")));
            finish();
        }
    }
}
