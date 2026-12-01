package com.frankphoto.app

import android.app.Activity
import android.os.Build
import android.view.View
import android.webkit.JavascriptInterface
import android.webkit.WebView
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat

/**
 * Нативный мост Android WebView <-> FrankPhoto Mini App (window.FrankPhotoAndroid).
 *
 * 1. Пробрасывает реальные системные WindowInsets (статус-бар, панель навигации, вырез камеры)
 *    в CSS-переменные --android-inset-top/right/bottom/left при любом размере и ориентации экрана.
 * 2. Скрывает и восстанавливает системные панели при полноэкранном просмотре медиа.
 *
 * Подключение в Activity:
 *   val bridge = ImmersiveWebViewBridge(this, webView)
 *   bridge.attach()
 */
class ImmersiveWebViewBridge(
    private val activity: Activity,
    private val webView: WebView,
) {
    fun attach() {
        webView.addJavascriptInterface(this, "FrankPhotoAndroid")
        ViewCompat.setOnApplyWindowInsetsListener(webView) { v, windowInsets ->
            val bars = windowInsets.getInsets(
                WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout()
            )
            val density = v.resources.displayMetrics.density.coerceAtLeast(1f)
            val topDp = (bars.top / density)
            val rightDp = (bars.right / density)
            val bottomDp = (bars.bottom / density)
            val leftDp = (bars.left / density)
            val js = """
                (function(){
                  var r = document.documentElement && document.documentElement.style;
                  if (!r) return;
                  r.setProperty('--android-inset-top', '${String.format(java.util.Locale.US, "%.1f", topDp)}px');
                  r.setProperty('--android-inset-right', '${String.format(java.util.Locale.US, "%.1f", rightDp)}px');
                  r.setProperty('--android-inset-bottom', '${String.format(java.util.Locale.US, "%.1f", bottomDp)}px');
                  r.setProperty('--android-inset-left', '${String.format(java.util.Locale.US, "%.1f", leftDp)}px');
                })();
            """.trimIndent()
            webView.post { webView.evaluateJavascript(js, null) }
            windowInsets
        }
        ViewCompat.requestApplyInsets(webView)
    }

    @JavascriptInterface
    fun setImmersiveMode(enable: Boolean) {
        activity.runOnUiThread {
            val window = activity.window ?: return@runOnUiThread
            val decorView = window.decorView
            WindowCompat.setDecorFitsSystemWindows(window, !enable)
            val controller = WindowCompat.getInsetsController(window, decorView)
            if (enable) {
                controller.systemBarsBehavior =
                    WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
                controller.hide(WindowInsetsCompat.Type.systemBars())
                if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) {
                    @Suppress("DEPRECATION")
                    decorView.systemUiVisibility = (
                        View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                            or View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                            or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                            or View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                            or View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                            or View.SYSTEM_UI_FLAG_FULLSCREEN
                        )
                }
            } else {
                controller.show(WindowInsetsCompat.Type.systemBars())
                if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) {
                    @Suppress("DEPRECATION")
                    decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_VISIBLE
                }
            }
            ViewCompat.requestApplyInsets(webView)
        }
    }

    @JavascriptInterface
    fun enterImmersiveFullscreen() = setImmersiveMode(true)

    @JavascriptInterface
    fun exitImmersiveFullscreen() = setImmersiveMode(false)

    @JavascriptInterface
    fun setSystemBarColor(hexColor: String) {
        activity.runOnUiThread {
            try {
                val color = android.graphics.Color.parseColor(hexColor)
                activity.window?.statusBarColor = color
                activity.window?.navigationBarColor = color
            } catch (_: IllegalArgumentException) {
            }
        }
    }
}
