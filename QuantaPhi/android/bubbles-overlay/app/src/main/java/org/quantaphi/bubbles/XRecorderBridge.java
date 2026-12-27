package org.quantaphi.bubbles;

import android.content.Context;
import android.content.Intent;
import android.os.Handler;
import android.widget.Toast;
import java.util.function.Consumer;

/** Controls the installed XRecorder without faking Android permission or recording state. */
final class XRecorderBridge {
    static final String PACKAGE = "videoeditor.videorecorder.screenrecorder";
    private XRecorderBridge() {}
    static boolean installed(Context context) {
        return context.getPackageManager().getLaunchIntentForPackage(PACKAGE) != null;
    }
    static boolean recordingVerified(Context context) {
        return BrainNotes.prefs(context).getBoolean("x_recorder_verified", false)
            && BrainLearningService.xControlVisible("stop");
    }
    static void request(Context context, String action, Handler main) {
        request(context, action, main, null);
    }
    static void request(Context context, String action, Handler main, Consumer<String> feedback) {
        if (!"start".equals(action) && !"stop".equals(action) && !"toggle".equals(action))
            throw new IllegalArgumentException("Unsupported XRecorder control");
        if (!installed(context)) {
            update(context, "unavailable", "XRecorder is not installed.", false);
            return;
        }
        if (!"stop".equals(action) && BrainNotes.prefs(context).getBoolean("capture_active", false)) {
            update(context, "blocked", "Finish current screen capture first.", false);
            return;
        }
        if (!"stop".equals(action) && MediaNotes.active(context)) {
            update(context, "blocked", "Stop phone audio capture before recording.", false);
            return;
        }
        if ("start".equals(action) && recordingVerified(context)) {
            if (feedback != null) feedback.accept("recording");
            return;
        }
        if ("toggle".equals(action)) action = BrainNotes.prefs(context)
            .getBoolean("x_recorder_verified", false) ? "stop" : "start";
        final String wanted = action;
        final long generation = BrainLearningService.consentGeneration();
        update(context, wanted.equals("start") ? "starting" : "stopping",
            wanted.equals("start") ? "Starting…" : "Stopping…", false);
        String tapped = BrainLearningService.tapXRecorderControl(wanted);
        if (tapped.startsWith("XRecorder tap sent:")) {
            verify(context, wanted, main, feedback, 0, generation);
            return;
        }
        Intent launch = context.getPackageManager().getLaunchIntentForPackage(PACKAGE);
        if (launch == null) {
            update(context, "unavailable", "XRecorder isn't ready.", false);
            return;
        }
        try {
            context.startActivity(launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                | Intent.FLAG_ACTIVITY_SINGLE_TOP));
            tapAfterLaunch(context, wanted, main, feedback, 0, generation);
        } catch (RuntimeException error) {
            update(context, "unavailable", "XRecorder couldn't open.", false);
        }
    }
    // App UI can take longer than one animation frame; retry only the labeled
    // control, never use fixed screen coordinates or Android consent buttons.
    private static void tapAfterLaunch(Context context, String wanted, Handler main,
            Consumer<String> feedback, int attempt, long generation) {
        main.postDelayed(() -> {
            if (!BrainLearningService.consentStillValid(generation)) return;
            String result = BrainLearningService.tapXRecorderControl(wanted);
            if (result.startsWith("XRecorder tap sent:")) {
                verify(context, wanted, main, feedback, 0, generation);
            } else if (attempt < 8) {
                tapAfterLaunch(context, wanted, main, feedback, attempt + 1, generation);
            } else {
                update(context, "needs_tap", "stop".equals(wanted)
                    ? "Tap XRecorder's Stop control." : "Tap XRecorder to record.", false);
            }
        }, attempt == 0 ? 450L : 350L);
    }

    private static void verify(Context context, String wanted, Handler main, Consumer<String> feedback, int attempt, long generation) {
        main.postDelayed(() -> {
            if (!BrainLearningService.consentStillValid(generation)) return;
            boolean visible = BrainLearningService.xControlVisible("start".equals(wanted) ? "stop" : "start");
            if (visible) {
                boolean recording = "start".equals(wanted);
                update(context, recording ? "recording" : "stopped",
                    recording ? "Recording." : "Stopped.", recording);
                if (feedback != null) feedback.accept(recording ? "recording" : "stopped");
            } else if (attempt < 5) {
                verify(context, wanted, main, feedback, attempt + 1, generation);
            } else update(context, "needs_tap",
                "start".equals(wanted) ? "Check XRecorder's recording control." : "Check XRecorder's Stop control.", false);
        }, 400L);
    }
    private static void update(Context context, String phase, String message, boolean verified) {
        BrainNotes.prefs(context).edit()
            .putString("x_recorder_phase", phase)
            .putString("x_recorder_state", message)
            .putBoolean("x_recorder_verified", verified).apply();
        if ("blocked".equals(phase) || "unavailable".equals(phase))
            Toast.makeText(context, message, Toast.LENGTH_SHORT).show();
    }
}
