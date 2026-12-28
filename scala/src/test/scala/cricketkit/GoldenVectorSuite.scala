package cricketkit

import java.nio.file.{Files, Path}

import munit.FunSuite

class GoldenVectorSuite extends FunSuite:
  test("shared delivery golden vectors match Scala scoring"):
    val candidates = Seq(
      Path.of("../tests/fixtures/golden/delivery_vectors.csv"),
      Path.of("tests/fixtures/golden/delivery_vectors.csv")
    )
    val fixture = candidates.find(path => Files.exists(path)).getOrElse(
      fail("Could not locate shared delivery golden-vector CSV")
    )
    val rows = Files.readString(fixture).linesIterator.drop(1).filter(_.nonEmpty).toList
    assert(rows.nonEmpty)
    rows.foreach: row =>
      val fields = row.split(",", -1)
      val name = fields(0)
      val delivery = Delivery(
        batterRuns = fields(1).toInt,
        extras = Extras(
          wides = fields(2).toInt,
          noBalls = fields(3).toInt,
          byes = fields(4).toInt,
          legByes = fields(5).toInt,
          penaltyRuns = fields(6).toInt
        ),
        wicket = fields(7).toBoolean
      )
      assertEquals(delivery.totalRuns, fields(8).toInt, name)
      assertEquals(if delivery.isLegal then 1 else 0, fields(9).toInt, name)
      assertEquals(if delivery.isWicket then 1 else 0, fields(10).toInt, name)
