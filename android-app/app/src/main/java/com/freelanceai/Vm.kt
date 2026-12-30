package com.freelanceai

import android.app.Application
import androidx.compose.runtime.*
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.*
import org.json.*
import java.net.*

class Vm(app: Application) : AndroidViewModel(app) {
    private val prefs = app.getSharedPreferences("cfg", 0)
    var url by mutableStateOf(prefs.getString("url", "http://127.0.0.1:8000")!!)
    var token by mutableStateOf(prefs.getString("token", "")!!)
    var dash by mutableStateOf(JSONObject())
    var tasks by mutableStateOf(JSONArray())
    var plugins by mutableStateOf(JSONArray())
    var approvals by mutableStateOf(JSONArray())
    var business by mutableStateOf(JSONObject())
    var message by mutableStateOf("")
    var online by mutableStateOf(false)

    init { viewModelScope.launch { while (true) { refresh(); delay(5000) } } }

    fun save() { prefs.edit().putString("url", url.trim()).putString("token", token.trim()).apply(); act(null) }

    private suspend fun call(path: String, body: JSONObject? = null, post: Boolean = false): String =
        withContext(Dispatchers.IO) {
            val c = URL(url.trim().trimEnd('/') + "/api/v1/" + path).openConnection() as HttpURLConnection
            try {
                c.connectTimeout = 8000; c.readTimeout = 40000
                c.setRequestProperty("Authorization", "Bearer " + token.trim())
                if (post || body != null) c.requestMethod = "POST"
                if (body != null) {
                    c.doOutput = true
                    c.setRequestProperty("Content-Type", "application/json")
                    c.outputStream.use { it.write(body.toString().toByteArray()) }
                }
                val ok = c.responseCode < 300
                val text = (if (ok) c.inputStream else c.errorStream)?.bufferedReader()?.use { it.readText() } ?: ""
                if (!ok) error("${c.responseCode}: $text")
                text
            } finally { c.disconnect() }
        }

    private suspend fun refresh() {
        try {
            dash = JSONObject(call("dashboard"))
            tasks = JSONArray(call("tasks"))
            plugins = JSONArray(call("plugins"))
            approvals = JSONArray(call("approvals"))
            business = JSONObject(call("business"))
            online = true
        } catch (e: CancellationException) { throw e }
        catch (e: Exception) { online = false; message = e.message ?: "Connection failed" }
    }

    fun act(path: String?, body: JSONObject? = null) {
        viewModelScope.launch {
            try {
                if (path != null) message = call(path, body, true)
                refresh()
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) { message = e.message ?: "Failed" }
        }
    }
}
