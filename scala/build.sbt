ThisBuild / scalaVersion := "3.8.4"
ThisBuild / version := "1.10.0"
ThisBuild / organization := "io.github.googlehub67"

lazy val root = (project in file("."))
  .settings(
    name := "cricketkit-scala",
    libraryDependencies += "org.scalameta" %% "munit" % "1.3.7" % Test
  )
