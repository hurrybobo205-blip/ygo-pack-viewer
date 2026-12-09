package com.ygo.packviewer;

import android.app.Activity;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Bundle;
import android.view.KeyEvent;
import android.widget.TextView;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.net.HttpURLConnection;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NetworkInterface;
import java.net.Socket;
import java.net.URL;
import java.util.ArrayList;
import java.util.Enumeration;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.atomic.AtomicReference;

public class MainActivity extends Activity {
    private static final int SERVER_PORT = 8765;
    private WebView web;
    private SharedPreferences sp;
    private volatile boolean scanning = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        sp = getSharedPreferences("ygo", MODE_PRIVATE);
        final Thread.UncaughtExceptionHandler def = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler(new Thread.UncaughtExceptionHandler() {
            @Override
            public void uncaughtException(Thread t, Throwable e) {
                writeCrash("线程 " + t.getName() + "\n" + android.util.Log.getStackTraceString(e));
                if (def != null) def.uncaughtException(t, e);
            }
        });
        try {
            setupWebView();
        } catch (Throwable t) {
            writeCrash("onCreate\n" + android.util.Log.getStackTraceString(t));
            showError(t);
        }
    }

    private void writeCrash(String text) {
        try {
            java.io.File dir = getExternalFilesDir(null);
            if (dir == null) return;
            java.io.File f = new java.io.File(dir, "crash.txt");
            java.io.FileOutputStream out = new java.io.FileOutputStream(f, true);
            out.write((new java.util.Date().toString() + "\n" + text + "\n\n").getBytes("UTF-8"));
            out.close();
        } catch (Throwable ignored) {
        }
    }

    private void setupWebView() {
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowContentAccess(true);
        s.setAllowFileAccessFromFileURLs(true);
        s.setAllowUniversalAccessFromFileURLs(true);
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(true);
        s.setSupportZoom(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setDatabaseEnabled(true);

        try {
            web.addJavascriptInterface(new Bridge(), "YGO_NATIVE");
        } catch (Throwable ignored) {
            // 桥接不可用时页面仍可用（只是不能存更新后的数据）
        }
        web.setWebViewClient(new WebViewClient());
        web.setWebChromeClient(new WebChromeClient());
        web.setBackgroundColor(0xFFF2F4F9);

        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
    }

    private void showError(Throwable t) {
        TextView tv = new TextView(this);
        tv.setText("加载失败：" + t + "\n\n崩溃日志：Android/data/com.ygo.packviewer/files/crash.txt");
        tv.setPadding(48, 96, 48, 48);
        tv.setTextSize(14);
        setContentView(tv);
    }

    @Override
    protected void onResume() {
        super.onResume();
        try {
            if (web != null) web.evaluateJavascript("window.__ygoResume && window.__ygoResume()", null);
        } catch (Throwable ignored) {
        }
    }

    private String readAll(File f) {
        try {
            FileInputStream in = new FileInputStream(f);
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) bos.write(buf, 0, n);
            in.close();
            return new String(bos.toByteArray(), "UTF-8");
        } catch (Exception e) {
            return "";
        }
    }

    private String localIp() {
        try {
            Enumeration<NetworkInterface> nifs = NetworkInterface.getNetworkInterfaces();
            while (nifs.hasMoreElements()) {
                NetworkInterface nif = nifs.nextElement();
                if (!nif.isUp() || nif.isLoopback()) continue;
                Enumeration<InetAddress> addrs = nif.getInetAddresses();
                while (addrs.hasMoreElements()) {
                    InetAddress a = addrs.nextElement();
                    if (a instanceof Inet4Address && !a.isLoopbackAddress() && a.isSiteLocalAddress()) {
                        return a.getHostAddress();
                    }
                }
            }
        } catch (Exception e) {
            // ignore
        }
        return null;
    }

    private String httpGet(String url, int timeoutMs) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(url).openConnection();
            c.setConnectTimeout(timeoutMs);
            c.setReadTimeout(timeoutMs);
            c.setRequestProperty("Cache-Control", "no-store");
            if (c.getResponseCode() != 200) return null;
            java.io.BufferedReader r = new java.io.BufferedReader(
                    new java.io.InputStreamReader(c.getInputStream(), "UTF-8"));
            StringBuilder sb = new StringBuilder();
            String line;
            while ((line = r.readLine()) != null) sb.append(line);
            r.close();
            return sb.toString();
        } catch (Exception e) {
            return null;
        } finally {
            if (c != null) c.disconnect();
        }
    }

    /** 扫描同一网段里的更新服务（端口 8765），返回 http://ip:8765 或空串。 */
    private String scanLan() {
        final String ip = localIp();
        if (ip == null) return "";
        final String prefix = ip.substring(0, ip.lastIndexOf('.') + 1);
        final AtomicReference<String> found = new AtomicReference<>("");
        ExecutorService pool = Executors.newFixedThreadPool(48);
        List<Future<?>> futures = new ArrayList<>();
        for (int i = 1; i <= 254; i++) {
            final String host = prefix + i;
            if (host.equals(ip)) continue;
            futures.add(pool.submit(new Runnable() {
                @Override
                public void run() {
                    if (!found.get().isEmpty()) return;
                    Socket s = new Socket();
                    try {
                        s.connect(new InetSocketAddress(host, SERVER_PORT), 120);
                        String base = "http://" + host + ":" + SERVER_PORT;
                        String body = httpGet(base + "/版本.json", 900);
                        if (body != null && body.contains("md5")) found.compareAndSet("", base);
                    } catch (Exception e) {
                        // not this host
                    } finally {
                        try { s.close(); } catch (Exception e) { }
                    }
                }
            }));
        }
        long deadline = System.currentTimeMillis() + 5000;
        while (System.currentTimeMillis() < deadline && found.get().isEmpty()) {
            try { Thread.sleep(40); } catch (Exception e) { }
        }
        pool.shutdownNow();
        return found.get();
    }

    private void startDiscovery() {
        if (scanning) return;
        scanning = true;
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    String found = scanLan();
                    if (!found.isEmpty()) sp.edit().putString("server", found).apply();
                } finally {
                    scanning = false;
                }
            }
        }).start();
    }

    public class Bridge {
        @JavascriptInterface
        public String loadData() {
            File f = new File(getFilesDir(), "ygo-data.json");
            if (!f.exists()) return "";
            return readAll(f);
        }

        @JavascriptInterface
        public String loadMd5() {
            return sp.getString("md5", "");
        }

        @JavascriptInterface
        public void saveData(String json, String md5) {
            try {
                File f = new File(getFilesDir(), "ygo-data.json");
                FileOutputStream out = new FileOutputStream(f);
                out.write(json.getBytes("UTF-8"));
                out.close();
                sp.edit().putString("md5", md5 == null ? "" : md5).apply();
            } catch (Exception e) {
                // ignore
            }
        }

        @JavascriptInterface
        public String getServer() {
            return sp.getString("server", "");
        }

        @JavascriptInterface
        public void setServer(String url) {
            sp.edit().putString("server", url == null ? "" : url).apply();
        }

        @JavascriptInterface
        public void rescan() {
            startDiscovery();
        }

        /** 异步 GET：后台线程抓取，完成后回调 JS 的 window.__netCb(id, body)，不阻塞界面。 */
        @JavascriptInterface
        public void getAsync(String url, String ua, String referer, String cbId) {
            final String u = url, uaS = ua, ref = referer, id = cbId;
            new Thread(new Runnable() {
                @Override
                public void run() {
                    String body = fetchHtmlSync(u, uaS, ref);
                    String js = "window.__netCb && window.__netCb("
                            + org.json.JSONObject.quote(id) + ","
                            + org.json.JSONObject.quote(body == null ? "" : body) + ")";
                    try {
                        web.post(new Runnable() {
                            @Override
                            public void run() {
                                try { web.evaluateJavascript(js, null); } catch (Throwable t) { }
                            }
                        });
                    } catch (Throwable t) { }
                }
            }).start();
        }

        /** 带自定义 UA / Referer 的 GET（KONAMI 官方新闻站需要浏览器 UA）。 */
        @JavascriptInterface
        public String fetchHtml(String url, String ua, String referer) {
            return fetchHtmlSync(url, ua, referer);
        }

        private String fetchHtmlSync(String url, String ua, String referer) {
            if (url == null || !url.startsWith("https://")) return "";
            HttpURLConnection c = null;
            java.io.InputStream in = null;
            try {
                c = (HttpURLConnection) new URL(url).openConnection();
                c.setConnectTimeout(15000);
                c.setReadTimeout(25000);
                c.setInstanceFollowRedirects(true);
                c.setRequestProperty("User-Agent", (ua == null || ua.isEmpty())
                        ? "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                        : ua);
                c.setRequestProperty("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8");
                c.setRequestProperty("Accept-Language", "ja,zh-CN;q=0.8,en;q=0.6");
                if (referer != null && !referer.isEmpty()) c.setRequestProperty("Referer", referer);
                if (c.getResponseCode() != 200) return "";
                in = c.getInputStream();
                java.io.ByteArrayOutputStream bos = new java.io.ByteArrayOutputStream();
                byte[] buf = new byte[8192];
                int n;
                while ((n = in.read(buf)) > 0) bos.write(buf, 0, n);
                return new String(bos.toByteArray(), "UTF-8");
            } catch (Exception e) {
                return "";
            } finally {
                try { if (in != null) in.close(); } catch (Exception e) { }
                if (c != null) c.disconnect();
            }
        }

        /** 下载 APK 到 App 目录，返回本地路径（失败返回空串）。 */
        @JavascriptInterface
        public String downloadApk(String url) {
            if (url == null || !url.startsWith("https://")) return "";
            File dir = getExternalFilesDir(null);
            if (dir == null) dir = getFilesDir();
            File out = new File(dir, "update.apk");
            HttpURLConnection c = null;
            java.io.InputStream in = null;
            java.io.FileOutputStream fos = null;
            try {
                c = (HttpURLConnection) new URL(url).openConnection();
                c.setConnectTimeout(20000);
                c.setReadTimeout(120000);
                c.setInstanceFollowRedirects(true);
                c.setRequestProperty("User-Agent", "Mozilla/5.0");
                c.setRequestProperty("Accept", "application/octet-stream");
                if (c.getResponseCode() != 200) return "";
                in = c.getInputStream();
                fos = new java.io.FileOutputStream(out);
                byte[] buf = new byte[65536];
                int n;
                long total = 0;
                while ((n = in.read(buf)) > 0) {
                    fos.write(buf, 0, n);
                    total += n;
                }
                fos.flush();
                if (total < 100000) return "";
                return out.getAbsolutePath();
            } catch (Exception e) {
                return "";
            } finally {
                try { if (fos != null) fos.close(); } catch (Exception e) { }
                try { if (in != null) in.close(); } catch (Exception e) { }
                if (c != null) c.disconnect();
            }
        }

        private String sha256Of(File f) {
            java.io.InputStream in = null;
            try {
                java.security.MessageDigest md = java.security.MessageDigest.getInstance("SHA-256");
                in = new java.io.FileInputStream(f);
                byte[] buf = new byte[65536];
                int n;
                while ((n = in.read(buf)) > 0) md.update(buf, 0, n);
                byte[] d = md.digest();
                StringBuilder sb = new StringBuilder();
                for (byte b : d) sb.append(String.format("%02x", b));
                return sb.toString();
            } catch (Exception e) {
                return "";
            } finally {
                try { if (in != null) in.close(); } catch (Exception e) { }
            }
        }

        @JavascriptInterface
        public boolean installApk(String path) {
            return installApk(path, "");
        }

        @JavascriptInterface
        public boolean installApk(String path, String sha256) {
            try {
                File dir = getExternalFilesDir(null);
                if (dir == null) dir = getFilesDir();
                File f = new File(path == null ? "" : path);
                if (!f.exists()) return false;
                if (f.getParentFile() == null) return false;
                if (!f.getParentFile().getAbsolutePath().equals(dir.getAbsolutePath())) return false;
                if (sha256 != null && sha256.length() == 64) {
                    String actual = sha256Of(f);
                    if (!actual.equalsIgnoreCase(sha256)) return false;
                }
                Uri uri = ApkProvider.uriFor(f.getName());
                android.content.Intent i = new android.content.Intent(android.content.Intent.ACTION_VIEW);
                i.setDataAndType(uri, "application/vnd.android.package-archive");
                i.addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION);
                i.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
                return true;
            } catch (Throwable t) {
                return false;
            }
        }

        private void emitDl(String id, String stage, int pct, String path, String err) {
            org.json.JSONObject o = new org.json.JSONObject();
            try {
                o.put("stage", stage);
                o.put("pct", pct);
                o.put("path", path == null ? "" : path);
                o.put("err", err == null ? "" : err);
            } catch (Exception e) {
                return;
            }
            final String js = "window.__dlCb && window.__dlCb("
                    + org.json.JSONObject.quote(id) + "," + o.toString() + ")";
            try {
                web.post(new Runnable() {
                    @Override
                    public void run() {
                        try { web.evaluateJavascript(js, null); } catch (Throwable t) { }
                    }
                });
            } catch (Throwable t) { }
        }

        /** 异步下载 APK：后台线程下载 + 进度回调，不阻塞界面。 */
        @JavascriptInterface
        public void downloadApkAsync(String url, String sha256, String cbId) {
            final String u = url, sha = sha256, id = cbId;
            new Thread(new Runnable() {
                @Override
                public void run() {
                    File dir = getExternalFilesDir(null);
                    if (dir == null) dir = getFilesDir();
                    File out = new File(dir, "update.apk");
                    File tmp = new File(dir, "update.apk.part");
                    HttpURLConnection c = null;
                    java.io.InputStream in = null;
                    java.io.FileOutputStream fos = null;
                    try {
                        if (u == null || !u.startsWith("https://")) { emitDl(id, "error", -1, "", "bad url"); return; }
                        c = (HttpURLConnection) new URL(u).openConnection();
                        c.setConnectTimeout(15000);
                        c.setReadTimeout(60000);
                        c.setInstanceFollowRedirects(true);
                        c.setRequestProperty("User-Agent", "Mozilla/5.0");
                        c.setRequestProperty("Accept", "application/octet-stream");
                        int code = c.getResponseCode();
                        if (code != 200) { emitDl(id, "error", -1, "", "HTTP " + code); return; }
                        long total = c.getContentLengthLong();
                        in = c.getInputStream();
                        fos = new java.io.FileOutputStream(tmp);
                        byte[] buf = new byte[65536];
                        long got = 0;
                        int n, lastPct = -1;
                        while ((n = in.read(buf)) > 0) {
                            fos.write(buf, 0, n);
                            got += n;
                            if (total > 0) {
                                int pct = (int) (got * 100 / total);
                                if (pct / 5 != lastPct / 5) {
                                    lastPct = pct;
                                    emitDl(id, "progress", pct, "", "");
                                }
                            }
                        }
                        fos.flush();
                        fos.close();
                        fos = null;
                        if (got < 100000) { emitDl(id, "error", -1, "", "too small"); return; }
                        if (sha != null && sha.length() == 64) {
                            String actual = sha256Of(tmp);
                            if (!actual.equalsIgnoreCase(sha)) {
                                tmp.delete();
                                emitDl(id, "error", -1, "", "sha mismatch");
                                return;
                            }
                        }
                        if (out.exists() && !out.delete()) { }
                        if (!tmp.renameTo(out)) {
                            java.io.FileInputStream fis = new java.io.FileInputStream(tmp);
                            java.io.FileOutputStream o2 = new java.io.FileOutputStream(out);
                            byte[] b2 = new byte[65536];
                            int k;
                            while ((k = fis.read(b2)) > 0) o2.write(b2, 0, k);
                            o2.close();
                            fis.close();
                            tmp.delete();
                        }
                        emitDl(id, "done", 100, out.getAbsolutePath(), "");
                    } catch (Exception e) {
                        emitDl(id, "error", -1, "", String.valueOf(e));
                    } finally {
                        try { if (fos != null) fos.close(); } catch (Exception e) { }
                        try { if (in != null) in.close(); } catch (Exception e) { }
                        if (c != null) c.disconnect();
                    }
                }
            }).start();
        }

        /** 用系统浏览器打开外部链接（新闻原文）。 */
        @JavascriptInterface
        public void openUrl(String url) {
            try {
                if (url != null && (url.startsWith("http://") || url.startsWith("https://"))) {
                    android.content.Intent i = new android.content.Intent(
                            android.content.Intent.ACTION_VIEW, android.net.Uri.parse(url));
                    i.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK);
                    startActivity(i);
                }
            } catch (Throwable ignored) {
            }
        }

        /** 原生 HTTP GET（不受网页跨域限制），给维基兜底用。 */
        @JavascriptInterface
        public String httpGet(String url) {
            if (url == null || !(url.startsWith("https://") || url.startsWith("http://"))) return "";
            String body = MainActivity.this.httpGet(url, 15000);
            return body == null ? "" : body;
        }
    }

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_BACK && web != null && web.canGoBack()) {
            web.goBack();
            return true;
        }
        return super.onKeyDown(keyCode, event);
    }

    @Override
    protected void onDestroy() {
        if (web != null) {
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
