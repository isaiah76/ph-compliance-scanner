package ph.example.rideshare

import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject

class LocationUploader {

    private val client = OkHttpClient()

    fun send(deviceId: String, latitude: Double, longitude: Double, timestamp: Long) {
        val payload = JSONObject()
            .put("device_id", deviceId)
            .put("lat", latitude)
            .put("lng", longitude)
            .put("ts", timestamp)
        val request = Request.Builder()
            .url("$BASE_URL/v1/locations")
            .post(payload.toString().toRequestBody(JSON))
            .build()
        client.newCall(request).enqueue(NoopCallback)
    }

    companion object {
        private const val BASE_URL = "https://us-west-2.api.geofleet.io"
        private val JSON = "application/json".toMediaType()
    }
}
