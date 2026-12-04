using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

[assembly: AssemblyTitle("A Letter Dated Tomorrow Discord Rich Presence")]
[assembly: AssemblyCompany("KotyarkichDev")]
[assembly: AssemblyCopyright("© 2026 KotyarkichDev")]

internal sealed class DiscordPresenceBridge
{
    private static readonly JavaScriptSerializer Json = new JavaScriptSerializer();
    private NamedPipeClientStream pipe;
    private readonly string appId;
    private readonly int pid;
    private readonly string statePath;
    private readonly string logPath;

    private DiscordPresenceBridge(string appId, int pid, string statePath)
    {
        this.appId = appId;
        this.pid = pid;
        this.statePath = statePath;
        logPath = Path.Combine(Path.GetDirectoryName(statePath), "logs", "discord_rpc.log");
    }

    private static void Main(string[] args)
    {
        int pid;
        ulong appId;
        if (args.Length != 3 || !UInt64.TryParse(args[0], out appId) || !Int32.TryParse(args[1], out pid) || !File.Exists(args[2]))
            return;
        try
        {
            using (Process game = Process.GetProcessById(pid))
                new DiscordPresenceBridge(args[0], pid, args[2]).Run(game);
        }
        catch (ArgumentException) { }
        catch (InvalidOperationException) { }
    }

    private void Run(Process game)
    {
        string sent = null;
        var clock = Stopwatch.StartNew();
        long retryAt = 0;
        long sendAt = 0;
        while (!game.WaitForExit(1000))
        {
            try
            {
                if (!File.Exists(statePath))
                    continue;
                string snapshot = File.ReadAllText(statePath);
                if (snapshot == sent && clock.ElapsedMilliseconds < sendAt + 45000)
                    continue;
                var state = Json.Deserialize<Dictionary<string, object>>(snapshot);
                object activity;
                if (!state.TryGetValue("activity", out activity))
                    continue;
                if (activity == null && pipe == null)
                    continue;
                if (pipe == null && clock.ElapsedMilliseconds >= retryAt)
                {
                    retryAt = clock.ElapsedMilliseconds + 60000;
                    Connect();
                }
                if (pipe == null || (activity != null && clock.ElapsedMilliseconds < sendAt))
                    continue;
                SetActivity(activity);
                sent = activity == null ? null : snapshot;
                sendAt = clock.ElapsedMilliseconds + 15000;
                if (activity == null)
                {
                    Disconnect();
                    retryAt = 0;
                }
            }
            catch (InvalidDataException)
            {
                Log("Discord rejected the handshake.");
                break;
            }
            catch (IOException)
            {
                Disconnect();
                retryAt = clock.ElapsedMilliseconds + 60000;
                sent = null;
                Log("Discord IPC connection or local state unavailable.");
            }
            catch (TimeoutException)
            {
                Disconnect();
                retryAt = clock.ElapsedMilliseconds + 60000;
                sent = null;
                Log("Discord IPC response timed out.");
            }
        }
        Disconnect();
    }

    private void Connect()
    {
        for (int index = 0; index < 10; index++)
        {
            var candidate = new NamedPipeClientStream(".", "discord-ipc-" + index, PipeDirection.InOut, PipeOptions.Asynchronous);
            try { candidate.Connect(75); }
            catch (TimeoutException) { candidate.Dispose(); continue; }
            catch (IOException) { candidate.Dispose(); continue; }
            pipe = candidate;
            Send(0, Json.Serialize(new { v = 1, client_id = appId }));
            var ready = Receive();
            if (!ready.ContainsKey("evt") || !Object.Equals(ready["evt"], "READY"))
                throw new InvalidDataException();
            return;
        }
    }

    private void SetActivity(object activity)
    {
        Send(1, Json.Serialize(new { cmd = "SET_ACTIVITY", args = new { pid, activity }, nonce = Guid.NewGuid().ToString() }));
        var response = Receive();
        if (response.ContainsKey("evt") && Object.Equals(response["evt"], "ERROR"))
            Log("Discord declined an activity update.");
    }

    private void Send(int opcode, string value)
    {
        byte[] payload = Encoding.UTF8.GetBytes(value);
        byte[] packet = new byte[8 + payload.Length];
        Buffer.BlockCopy(BitConverter.GetBytes(opcode), 0, packet, 0, 4);
        Buffer.BlockCopy(BitConverter.GetBytes(payload.Length), 0, packet, 4, 4);
        Buffer.BlockCopy(payload, 0, packet, 8, payload.Length);
        var task = pipe.WriteAsync(packet, 0, packet.Length);
        Wait(task);
    }

    private Dictionary<string, object> Receive()
    {
        for (int attempt = 0; attempt < 6; attempt++)
        {
            byte[] header = Read(8);
            int opcode = BitConverter.ToInt32(header, 0);
            int length = BitConverter.ToInt32(header, 4);
            if (length < 0 || length > 65536 || opcode == 2)
                throw new InvalidDataException();
            string payload = Encoding.UTF8.GetString(Read(length));
            if (opcode == 3)
                Send(4, payload);
            else if (opcode == 1)
                return Json.Deserialize<Dictionary<string, object>>(payload);
        }
        throw new TimeoutException();
    }

    private byte[] Read(int length)
    {
        byte[] bytes = new byte[length];
        int offset = 0;
        while (offset < length)
        {
            var task = pipe.ReadAsync(bytes, offset, length - offset);
            Wait(task);
            if (task.Result == 0)
                throw new IOException("Pipe closed.");
            offset += task.Result;
        }
        return bytes;
    }

    private static void Wait(System.Threading.Tasks.Task task)
    {
        try
        {
            if (!task.Wait(1200))
                throw new TimeoutException();
        }
        catch (AggregateException) { throw new IOException("Pipe operation failed."); }
    }

    private void Disconnect()
    {
        if (pipe != null)
            pipe.Dispose();
        pipe = null;
    }

    private void Log(string message)
    {
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(logPath));
            File.AppendAllText(logPath, DateTime.UtcNow.ToString("s") + " " + message + Environment.NewLine);
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }
}
