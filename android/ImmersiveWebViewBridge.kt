package com.frankphoto.app

import android.app.Activity
import android.os.Build
import android.view.View
import android.webkit.JavascriptInterface
import android.webkit.WebView
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat

/**
 * Нативный мост Android WebView <-> FrankPhoto Mini App (window.FrankPhotoAndroid).
 *
 * Полностью скрывает системный статус-бар и нижнюю панель навигации Android
 * при открытии фото/видео в полноэкранном режиме и гарантированно восстанавливает их
 * при выходе из просмотра.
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
