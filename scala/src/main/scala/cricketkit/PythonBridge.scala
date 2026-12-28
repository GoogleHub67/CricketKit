//> using dep com.lihaoyi::ujson:3.3.1

package cricketkit

import java.io.{BufferedReader, BufferedWriter, InputStreamReader, OutputStreamWriter}
import java.nio.charset.StandardCharsets
import java.nio.file.{Files, Path, Paths}
import java.util.concurrent.TimeUnit

/** Local JSON-lines client for CricketKit's authoritative Python application service. */
private[cricketkit] final class PythonBridge(
    database: Path,
    pythonCommand: Seq[String] = PythonBridge.defaultCommand
) extends AutoCloseable {
  private val currentDirectory = Paths.get(System.getProperty("user.dir")).toAbsolutePath.normalize()
  private val repositoryRoot =
    if currentDirectory.getFileName != null &&
        currentDirectory.getFileName.toString.equalsIgnoreCase("scala")
    then currentDirectory.getParent
    else currentDirectory

  private val builder = new ProcessBuilder(
    PythonBridge.launchCommand(pythonCommand)*
  )
  builder.directory(repositoryRoot.toFile)
  builder.environment().put("CRICKETKIT_DATABASE", database.toAbsolutePath.toString)
  builder.redirectError(ProcessBuilder.Redirect.INHERIT)
  private val process = builder.start()
  private val input = new BufferedReader(
    new InputStreamReader(process.getInputStream, StandardCharsets.UTF_8)
  )
  private val output = new BufferedWriter(
    new OutputStreamWriter(process.getOutputStream, StandardCharsets.UTF_8)
  )

  def request(command: ujson.Obj): ujson.Value = synchronized {
    require(process.isAlive, "Python scoring service is not running.")
    output.write(ujson.write(command))
    output.newLine()
    output.flush()
    val line = input.readLine()
    if (line == null) throw new IllegalStateException("Python scoring service closed its output.")
    val response = ujson.read(line)
    if (!response.obj.get("ok").exists(_.bool)) {
      val message = response.obj.get("error").map(_.str).getOrElse("Unknown Python service error.")
      throw new IllegalArgumentException(message)
    }
    response("result")
  }

  def ping(): ujson.Value = request(ujson.Obj("command" -> "ping"))

  override def close(): Unit = synchronized {
    try output.close() catch { case _: Exception => () }
    if (!process.waitFor(2, TimeUnit.SECONDS)) {
      process.destroy()
      if (!process.waitFor(1, TimeUnit.SECONDS)) {
        process.destroyForcibly()
        process.waitFor(1, TimeUnit.SECONDS)
      }
    }
    try input.close() catch { case _: Exception => () }
  }
}

private[cricketkit] object PythonBridge {
  private def packagedService: Option[Path] = {
    try {
      val location = Paths.get(
        classOf[PythonBridge].getProtectionDomain.getCodeSource.getLocation.toURI
      ).toAbsolutePath.normalize()
      val appLib = if (Files.isDirectory(location)) location else location.getParent
      val executable = if (isWindows) "cricketkit-service.exe" else "cricketkit-service"
      val candidate = appLib.resolve("python-service").resolve(executable)
      Option.when(Files.isRegularFile(candidate) && Files.isExecutable(candidate))(candidate)
    } catch {
      case _: Exception => None
    }
  }

  private def isWindows: Boolean =
    System.getProperty("os.name", "").toLowerCase(java.util.Locale.ROOT).contains("win")

  /** Prefer the bundled sidecar; use an installed interpreter for source checkouts. */
  val defaultCommand: Seq[String] = packagedService
    .map(path => Seq(path.toString))
    .getOrElse(if (isWindows) Seq("py", "-3.11") else Seq("python3"))

  private def launchCommand(command: Seq[String]): Seq[String] =
    if (packagedService.exists(path => command == Seq(path.toString))) command
    else command ++ Seq("-m", "cricketkit.bridge")
}
