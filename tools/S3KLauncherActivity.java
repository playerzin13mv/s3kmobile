package com.s3kmobile.launcher;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.LinkedList;
import java.util.Locale;

public class S3KLauncherActivity extends Activity {
    static final String VERSION = "v0.14";
    static final String NEXT_ACTIVITY = "__NEXT_ACTIVITY__";
    static final String DATA_NAME = "Data.rsdk";
    static final String ROM_NAME = "Sonic_Knuckles_wSonic3.bin";
    static final String CORE = "S3KCore";
    static final int REQ_DATA = 1, REQ_ROM = 2, REQ_PERM = 3;

    static File dir;
    final Handler ui = new Handler(Looper.getMainLooper());
    TextView status;
    Button btnPerm, btnData, btnRom, btnPlay;
    boolean logcatDumped = false;

    // ---------- LOG ----------
    static synchronized void log(String msg) {
        try {
            if (dir == null) return;
            File f = new File(dir, "S3KMobile_log.txt");
            FileOutputStream o = new FileOutputStream(f, true);
            String t = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(new Date());
            o.write((t + "  " + msg + "\n").getBytes("UTF-8"));
            o.close();
        } catch (Throwable ignored) { }
    }

    static String stack(Throwable e) {
        StringWriter sw = new StringWriter();
        e.printStackTrace(new PrintWriter(sw));
        return sw.toString();
    }

    void installCrashHandler() {
        final Thread.UncaughtExceptionHandler old = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler(new Thread.UncaughtExceptionHandler() {
            public void uncaughtException(Thread t, Throwable e) {
                log("CRASH (Java) na thread " + t.getName() + ":\n" + stack(e));
                if (old != null) old.uncaughtException(t, e);
            }
        });
    }

    // Salva o logcat da execucao anterior (pega crashes nativos do motor)
    void dumpLogcat() {
        if (logcatDumped || dir == null) return;
        logcatDumped = true;
        new Thread(new Runnable() {
            public void run() {
                try {
                    Process p = Runtime.getRuntime().exec(new String[]{"logcat", "-d", "-v", "time", "-t", "2000"});
                    BufferedReader r = new BufferedReader(new InputStreamReader(p.getInputStream()));
                    LinkedList<String> keep = new LinkedList<String>();
                    String l;
                    while ((l = r.readLine()) != null) {
                        String u = l.toLowerCase(Locale.US);
                        if (u.contains("fatal") || u.contains("signal") || u.contains("sdl") || u.contains("rsdk")
                                || u.contains("retro") || u.contains("androidruntime") || u.contains("s3k")
                                || u.contains("abort") || u.contains("exception") || u.contains("rsdk")) {
                            keep.add(l);
                            if (keep.size() > 500) keep.removeFirst();
                        }
                    }
                    FileOutputStream o = new FileOutputStream(new File(dir, "S3KMobile_logcat.txt"), false);
                    for (String s : keep) o.write((s + "\n").getBytes("UTF-8"));
                    o.close();
                } catch (Throwable e) {
                    log("Falha ao salvar logcat: " + e);
                }
            }
        }).start();
    }

    // ---------- PERMISSAO ----------
    boolean hasAccess() {
        if (Build.VERSION.SDK_INT >= 30) {
            try {
                return (Boolean) Environment.class.getMethod("isExternalStorageManager").invoke(null);
            } catch (Throwable e) {
                return false;
            }
        }
        return checkSelfPermission("android.permission.WRITE_EXTERNAL_STORAGE") == PackageManager.PERMISSION_GRANTED;
    }

    void askAccess() {
        if (Build.VERSION.SDK_INT >= 30) {
            try {
                Intent i = new Intent("android.settings.MANAGE_APP_ALL_FILES_ACCESS_PERMISSION",
                        Uri.parse("package:" + getPackageName()));
                startActivityForResult(i, REQ_PERM);
            } catch (Throwable e) {
                startActivityForResult(new Intent("android.settings.MANAGE_ALL_FILES_ACCESS_PERMISSION"), REQ_PERM);
            }
        } else {
            requestPermissions(new String[]{"android.permission.READ_EXTERNAL_STORAGE",
                    "android.permission.WRITE_EXTERNAL_STORAGE"}, REQ_PERM);
        }
    }

    // ---------- UI ----------
    int dp(int v) { return (int) (v * getResources().getDisplayMetrics().density); }

    Button mkBtn(String text, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(text);
        b.setOnClickListener(l);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.topMargin = dp(10);
        b.setLayoutParams(lp);
        return b;
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        installCrashHandler();
        ScrollView sv = new ScrollView(this);
        sv.setBackgroundColor(0xFF101018);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER_HORIZONTAL);
        root.setPadding(dp(24), dp(40), dp(24), dp(24));
        sv.addView(root);

        TextView title = new TextView(this);
        title.setText("S3KMOBILE " + VERSION);
        title.setTextSize(26);
        title.setTextColor(0xFFFFD400);
        title.setGravity(Gravity.CENTER);
        root.addView(title);

        status = new TextView(this);
        status.setTextSize(16);
        status.setTextColor(0xFFFFFFFF);
        status.setPadding(0, dp(20), 0, dp(10));
        root.addView(status);

        btnPerm = mkBtn("Dar acesso aos arquivos", new View.OnClickListener() {
            public void onClick(View v) { askAccess(); }
        });
        btnData = mkBtn("Importar Data.rsdk", new View.OnClickListener() {
            public void onClick(View v) { pick(REQ_DATA); }
        });
        btnRom = mkBtn("Importar ROM do Sonic 3 & Knuckles", new View.OnClickListener() {
            public void onClick(View v) { pick(REQ_ROM); }
        });
        btnPlay = mkBtn("Jogar mesmo assim (teste)", new View.OnClickListener() {
            public void onClick(View v) { launchGame(); }
        });
        root.addView(btnPerm);
        root.addView(btnData);
        root.addView(btnRom);
        root.addView(btnPlay);
        setContentView(sv);
    }

    @Override
    protected void onResume() {
        super.onResume();
        refresh();
    }

    void show(boolean perm, boolean data, boolean rom, boolean play) {
        btnPerm.setVisibility(perm ? View.VISIBLE : View.GONE);
        btnData.setVisibility(data ? View.VISIBLE : View.GONE);
        btnRom.setVisibility(rom ? View.VISIBLE : View.GONE);
        btnPlay.setVisibility(play ? View.VISIBLE : View.GONE);
    }

    void refresh() {
        if (!hasAccess()) {
            status.setText("Preciso de acesso aos arquivos do aparelho para criar a pasta S3KMobile.\n\n"
                    + "Toque no botao abaixo e ative a permissao.");
            show(true, false, false, false);
            return;
        }
        dir = new File(Environment.getExternalStorageDirectory(), "S3KMobile");
        if (!dir.exists() && !dir.mkdirs()) {
            status.setText("Nao consegui criar a pasta:\n" + dir.getAbsolutePath());
            show(true, false, false, false);
            return;
        }
        log("--- Launcher " + VERSION + " aberto (Android " + Build.VERSION.RELEASE + ", " + Build.MODEL + ")");
        dumpLogcat();

        boolean hasData = new File(dir, DATA_NAME).length() > 0;
        boolean hasRom = new File(dir, ROM_NAME).length() > 0;
        if (!hasCore()) {
            status.setText("Faltam arquivos essenciais do jogo.\n\nExtraia o " + CORE + ".zip dentro de:\n"
                    + new File(dir, "mods").getAbsolutePath() + "\n\nDepois abra o app de novo.");
            log("Pasta " + CORE + " ausente ou incompleta; jogo bloqueado");
            show(false, false, false, false);
            return;
        }
        enableCore();
        if (hasData && hasRom) {
            launchGame();
            return;
        }
        StringBuilder sb = new StringBuilder();
        sb.append("Pasta: ").append(dir.getAbsolutePath()).append("\n\n");
        sb.append(hasData ? "[OK] " : "[FALTA] ").append(DATA_NAME).append("\n");
        sb.append(hasRom ? "[OK] " : "[FALTA] ").append(ROM_NAME).append("\n\n");
        sb.append("Importe os arquivos que faltam (ou coloque direto na pasta).");
        status.setText(sb.toString());
        show(false, !hasData, !hasRom, hasData);
    }

    // ---------- MOD ESSENCIAL ----------
    boolean hasCore() {
        File core = new File(dir, "mods/" + CORE);
        return new File(core, "mod.ini").length() > 0
                && new File(core, "Data/Animations/Sonic.ani").length() > 0
                && new File(core, "Data/Sprites/Players/SonicS3_1.gif").length() > 0
                && new File(core, "Data/Sprites/Players/SonicS3_2.gif").length() > 0;
    }

    // Deixa o S3KCore sempre ativado em mods/modconfig.ini, sem mexer nos outros mods
    void enableCore() {
        try {
            File f = new File(dir, "mods/modconfig.ini");
            StringBuilder out = new StringBuilder("[mods]\n" + CORE + "=true\n");
            if (f.exists()) {
                BufferedReader r = new BufferedReader(new InputStreamReader(new java.io.FileInputStream(f), "UTF-8"));
                String l;
                while ((l = r.readLine()) != null) {
                    String t = l.trim();
                    if (t.length() == 0 || t.equalsIgnoreCase("[mods]") || t.startsWith(CORE + "=")) continue;
                    out.append(l).append("\n");
                }
                r.close();
            }
            FileOutputStream o = new FileOutputStream(f, false);
            o.write(out.toString().getBytes("UTF-8"));
            o.close();
        } catch (Throwable e) {
            log("Falha ao ativar o " + CORE + ": " + e);
        }
    }

    // ---------- IMPORTAR ----------
    void pick(int req) {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        startActivityForResult(i, req);
    }

    @Override
    protected void onActivityResult(int req, int res, final Intent data) {
        super.onActivityResult(req, res, data);
        if ((req == REQ_DATA || req == REQ_ROM) && res == RESULT_OK && data != null && data.getData() != null) {
            final Uri uri = data.getData();
            final String name = req == REQ_DATA ? DATA_NAME : ROM_NAME;
            status.setText("Copiando " + name + " ...");
            show(false, false, false, false);
            new Thread(new Runnable() {
                public void run() {
                    try {
                        InputStream in = getContentResolver().openInputStream(uri);
                        File out = new File(dir, name);
                        OutputStream o = new FileOutputStream(out, false);
                        byte[] buf = new byte[1 << 16];
                        long total = 0;
                        int n;
                        while ((n = in.read(buf)) > 0) {
                            o.write(buf, 0, n);
                            total += n;
                        }
                        o.close();
                        in.close();
                        log("Importado " + name + " (" + total + " bytes)");
                    } catch (Throwable e) {
                        log("ERRO ao importar " + name + ":\n" + stack(e));
                    }
                    ui.post(new Runnable() { public void run() { refresh(); } });
                }
            }).start();
        }
    }

    // ---------- JOGO ----------
    void launchGame() {
        try {
            log("Abrindo o jogo (" + NEXT_ACTIVITY + ")");
            Intent i = new Intent();
            i.setClassName(getPackageName(), NEXT_ACTIVITY);
            startActivity(i);
            finish();
        } catch (Throwable e) {
            log("ERRO ao abrir o jogo:\n" + stack(e));
            status.setText("Erro ao abrir o jogo. Veja S3KMobile_log.txt na pasta S3KMobile.");
        }
    }
}
