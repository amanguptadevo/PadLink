using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using UnityEngine;

public enum PadButton { Cross, Circle, Square, Triangle, Up, Down, Left, Right,
    L1, R1, L2, R2, L3, R3, Options, PS, Touchpad }

[DefaultExecutionOrder(-100)]
public class MobileInput : MonoBehaviour
{
    [Serializable] class Packet { public string pin; public float lx, ly, rx, ry; public int b; public long t; }

    public static MobileInput I { get; private set; }
    public int port = 8080;
    public Vector2 Move { get; private set; }
    public Vector2 Look { get; private set; }
    public bool Connected { get; private set; }

    TcpListener listener; TcpClient client; NetworkStream stream;
    readonly object gate = new object(), writeGate = new object();
    Packet latest = new Packet(); DateTime lastTime; int tapped, held, previous;
    string pin, ip = "unknown";

    public bool Get(PadButton k) => (held & (1 << (int)k)) != 0;
    public bool GetDown(PadButton k) => Get(k) && (previous & (1 << (int)k)) == 0;
    public void Vibrate(int ms) => Send("{\"v\":" + ms + "}");

    void Awake()
    {
        I = this;
        Application.runInBackground = true;
        pin = UnityEngine.Random.Range(1000, 10000).ToString();
        try {
            using (var s = new Socket(AddressFamily.InterNetwork, SocketType.Dgram, 0)) {
                s.Connect("8.8.8.8", 80);   // sends nothing, only picks the LAN adapter
                ip = ((IPEndPoint)s.LocalEndPoint).Address.ToString();
            }
        } catch (SocketException) { }
        listener = new TcpListener(IPAddress.Any, port);
        listener.Start();
        new Thread(Accept) { IsBackground = true }.Start();
    }

    void Accept()
    {
        while (true) {
            TcpClient c;
            try { c = listener.AcceptTcpClient(); } catch { return; }
            new Thread(() => Serve(c)) { IsBackground = true }.Start();
        }
    }

    static byte[] ReadExact(Stream s, int n)
    {
        var data = new byte[n];
        for (int i = 0; i < n; ) {
            int r = s.Read(data, i, n - i);
            if (r <= 0) throw new IOException("closed");
            i += r;
        }
        return data;
    }

    void Serve(TcpClient c)
    {
        try {
            c.NoDelay = true;
            c.ReceiveTimeout = 5000;
            var s = c.GetStream();
            var head = new StringBuilder();
            while (!head.ToString().EndsWith("\r\n\r\n") && head.Length < 4096)
                head.Append((char)ReadExact(s, 1)[0]);
            string key = null;
            foreach (var line in head.ToString().Split('\n'))
                if (line.StartsWith("Sec-WebSocket-Key:", StringComparison.OrdinalIgnoreCase))
                    key = line.Substring(18).Trim();
            if (key == null) return;
            var hash = SHA1.Create().ComputeHash(Encoding.ASCII.GetBytes(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"));
            var reply = Encoding.ASCII.GetBytes("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n" +
                "Connection: Upgrade\r\nSec-WebSocket-Accept: " + Convert.ToBase64String(hash) + "\r\n\r\n");
            s.Write(reply, 0, reply.Length);

            while (true) {
                var h = ReadExact(s, 2);
                int op = h[0] & 15, len = h[1] & 127;
                if (len == 126) { var e = ReadExact(s, 2); len = (e[0] << 8) | e[1]; }
                else if (len == 127) return;
                if ((h[1] & 128) == 0) return;
                var mask = ReadExact(s, 4);
                var body = ReadExact(s, len);
                for (int i = 0; i < len; i++) body[i] ^= mask[i % 4];
                if (op == 8) return;
                if (op != 1) continue;
                if (Encoding.UTF8.GetString(body).Contains("\"ev\"")) continue;
                var p = JsonUtility.FromJson<Packet>(Encoding.UTF8.GetString(body));
                if (p.pin != pin) { Write(s, "{\"err\":\"Wrong PIN\"}"); return; }
                lock (gate) {
                    if (client != c) { client?.Close(); client = c; stream = s; latest = new Packet(); }
                    tapped |= p.b & ~latest.b;
                    latest = p; lastTime = DateTime.UtcNow;
                }
                if (p.t > 0) Write(s, "{\"t\":" + p.t + "}");
            }
        }
        catch (Exception e) { Debug.Log("Controller disconnected: " + e.Message); }
        finally { c.Close(); }
    }

    void Write(NetworkStream s, string text)
    {
        var d = Encoding.UTF8.GetBytes(text);   // replies are always under 126 bytes
        lock (writeGate) { s.WriteByte(0x81); s.WriteByte((byte)d.Length); s.Write(d, 0, d.Length); }
    }

    void Send(string text)
    {
        if (!Connected) return;
        try { Write(stream, text); } catch (Exception) { }
    }

    void Update()
    {
        lock (gate) {
            // stop everything if the phone goes quiet
            Connected = (DateTime.UtcNow - lastTime).TotalSeconds < 0.5;
            previous = held;
            held = Connected ? latest.b | tapped : 0;
            tapped = 0;
            Move = Connected ? Vector2.ClampMagnitude(new Vector2(latest.lx, latest.ly), 1) : Vector2.zero;
            Look = Connected ? new Vector2(latest.rx, latest.ry) : Vector2.zero;
        }
    }

    void OnGUI() => GUI.Label(new Rect(10, 10, 500, 25),
        Connected ? "Controller connected" : $"Controller: IP {ip}   PIN {pin}");

    void OnDestroy() { listener?.Stop(); client?.Close(); }
}
