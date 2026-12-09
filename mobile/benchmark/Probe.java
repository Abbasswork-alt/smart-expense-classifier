package org.expense.probe;

import android.app.Instrumentation;
import android.app.UiAutomation;
import android.os.Bundle;
import android.os.ParcelFileDescriptor;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityNodeInfo;
import java.io.InputStream;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONObject;

public class Probe extends Instrumentation {
    static final String APP = "com.example.expense_mobile";
    UiAutomation ui;
    final String[][] samples = {{"paid the electricity bill","فواتير"},{"دفعت فاتورة الإنترنت","فواتير"},
        {"طلبت pizza للبيت","طعام"},{"Uber ride to airport","مواصلات"},{"زيارة طبيب الأسنان","صحة"},{"taxi من المطار","مواصلات"}};

    public void onCreate(Bundle args) { super.onCreate(args); start(); }
    void shell(String cmd) throws Exception {
        try (InputStream in = new ParcelFileDescriptor.AutoCloseInputStream(ui.executeShellCommand(cmd))) {
            byte[] buf = new byte[512];
            while(in.read(buf) != -1) {}
        }
    }
    AccessibilityNodeInfo find(AccessibilityNodeInfo node,String target) {
        if(node==null) return null;
        boolean match = target.equals("editor") ? node.isEditable() : target.contentEquals(
            String.valueOf(node.getText())) || target.equals(String.valueOf(node.getContentDescription()));
        if(match && node.isEnabled()) return node;
        for(int i=0;i<node.getChildCount();i++){
            AccessibilityNodeInfo child=find(node.getChild(i),target);
            if(child!=null) return child;
        }
        return null;
    }
    AccessibilityNodeInfo waitFor(String key) {
        long until=SystemClock.elapsedRealtime()+15000;
        do {
            AccessibilityNodeInfo result=find(ui.getRootInActiveWindow(),key);
            if(result!=null) return result;
            SystemClock.sleep(15);
        } while(SystemClock.elapsedRealtime()<until);
        throw new IllegalStateException("Missing visible control or expected category: "+key);
    }
    double predict(String[] sample) throws Exception {
        android.content.Intent clipboard=new android.content.Intent(getContext(),Paste.class);
        clipboard.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK);
        clipboard.putExtra("text",sample[0]);
        getContext().startActivity(clipboard);
        SystemClock.sleep(450);
        waitFor("editor").performAction(AccessibilityNodeInfo.ACTION_CLICK);
        // Flutter processes physical DEL through its text input connection.
        // Clear in both directions independently of cursor location or bidi order.
        shell("input keyevent KEYCODE_MOVE_END");
        shell("input keyevent --longpress KEYCODE_DEL");
        shell("input keyevent " + new String(new char[48]).replace("\0","67 ").trim());
        shell("input keycombination 113 50");
        waitFor(sample[0]);
        AccessibilityNodeInfo button=waitFor("صنّف المصروف");
        long start=SystemClock.elapsedRealtimeNanos();
        if(!button.performAction(AccessibilityNodeInfo.ACTION_CLICK)) throw new IllegalStateException("Click failed");
        waitFor(sample[1]);
        return (SystemClock.elapsedRealtimeNanos()-start)/1e6;
    }
    public void onStart() {
        Bundle out=new Bundle();
        try {
            ui=getUiAutomation();
            android.accessibilityservice.AccessibilityServiceInfo info=ui.getServiceInfo();
            info.notificationTimeout=0;
            ui.setServiceInfo(info);
            JSONArray runs=new JSONArray();
            for(int run=0;run<6;run++){
                shell("am force-stop "+APP);
                long start=SystemClock.elapsedRealtimeNanos();
                shell("am start -n "+APP+"/.MainActivity");
                predict(samples[run]);
                double cold=(SystemClock.elapsedRealtimeNanos()-start)/1e6;
                runs.put(new JSONObject().put("mode","cold").put("input",samples[run][0]).put("expected_observed",samples[run][1]).put("ms",cold));
                for(int j=1;j<=6;j++){
                    String[] sample=samples[(run+j)%6];
                    double warm=predict(sample);
                    runs.put(new JSONObject().put("mode","warm").put("input",sample[0]).put("expected_observed",sample[1]).put("ms",warm));
                }
            }
            out.putString("measurements",runs.toString());finish(-1,out);
        } catch(Throwable t){out.putString("failure",t.toString());finish(0,out);}
    }
}
