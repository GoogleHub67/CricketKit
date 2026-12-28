package cricketkit

import java.awt.Component
import java.awt.Container
import javax.swing.{JButton, JFrame, SwingUtilities}
import munit.FunSuite

final class UiAutomationSuite extends FunSuite:
  private def findButton(container: Container, name: String): Option[JButton] =
    container.getComponents.iterator
      .flatMap { component =>
        val direct =
          if component.isInstanceOf[JButton] && component.getName == name then
            Some(component.asInstanceOf[JButton])
          else None
        direct.iterator ++ (component match
          case nested: Container => findButton(nested, name).iterator
          case _ => Iterator.empty)
      }
      .take(1)
      .toList
      .headOption

  test("home screen exposes create and shared-history controls"):
    var app: CricketKitApp = null
    SwingUtilities.invokeAndWait(() =>
      app = new CricketKitApp()
      app.showForAutomation()
    )
    try
      var createFound = false
      var historyClicked = false
      SwingUtilities.invokeAndWait(() =>
        val frame = app.frameForAutomation
        assertEquals(frame.getTitle, "CricketKit | Match Centre")
        val create = findButton(frame.getContentPane, "create-match")
        val history = findButton(frame.getContentPane, "refresh-history")
        assert(create.nonEmpty, "Create-match control should be present")
        assert(history.nonEmpty, "History-refresh control should be present")
        createFound = create.exists(_.isEnabled)
        historyClicked = history.exists(button => button.isEnabled && button.getName == "refresh-history")
      )
      assert(createFound)
      assert(historyClicked)
    finally
      SwingUtilities.invokeAndWait(() => app.frameForAutomation.dispose())
