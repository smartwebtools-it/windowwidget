"""Solo per la prova su GitHub: aspetta la notifica di Windows del promemoria e preme davvero il pulsante «Rimanda»."""
import time

import comtypes.client

comtypes.client.GetModule("UIAutomationCore.dll")
from comtypes.gen import UIAutomationClient as U  # noqa: E402

ui = comtypes.client.CreateObject(U.CUIAutomation, interface=U.IUIAutomation)
name = ui.CreatePropertyCondition(U.UIA_NamePropertyId, "Rimanda di 10 minuti")
pressed, end = 0, time.monotonic() + 150
while pressed < 2 and time.monotonic() < end:
    try:
        b = ui.GetRootElement().FindFirst(U.TreeScope_Descendants, name)
        if b:
            b.GetCurrentPattern(U.UIA_InvokePatternId).QueryInterface(U.IUIAutomationInvokePattern).Invoke()
            pressed += 1
            print("premuto", pressed, time.strftime("%H:%M:%S"), flush=True)
    except Exception as e:
        print(repr(e), flush=True)
    time.sleep(1)
print("fine, premuti", pressed, flush=True)
from pycaw.pycaw import AudioUtilities  # noqa: E402

print("casse", AudioUtilities.GetSpeakers().FriendlyName, "microfono", getattr(AudioUtilities.GetMicrophone(), "FriendlyName", "?"))
