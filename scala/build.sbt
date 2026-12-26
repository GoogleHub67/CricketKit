ThisBuild / scalaVersion := "3.6.4"
ThisBuild / version := "1.0.0"
ThisBuild / organization := "io.github.googlehub67"

lazy val root = (project in file("."))
  .settings(
    name := "cricketkit-scala",
    libraryDependencies += "org.scalameta" %% "munit" % "1.0.2" % Test
  )
