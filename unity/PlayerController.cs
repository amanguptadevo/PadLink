using UnityEngine;

[RequireComponent(typeof(CharacterController))]
public class PlayerController : MonoBehaviour
{
    public Transform cameraPivot;   // child of the player, camera is its child
    public float walk = 4, sprint = 7, jumpHeight = 1.2f, gravity = -20, lookSpeed = 140;
    CharacterController body; float fall, pitch; bool crouch;

    void Start() => body = GetComponent<CharacterController>();

    void Update()
    {
        var pad = MobileInput.I;
        if (pad == null) return;

        transform.Rotate(0, pad.Look.x * lookSpeed * Time.deltaTime, 0);
        pitch = Mathf.Clamp(pitch - pad.Look.y * lookSpeed * Time.deltaTime, -60, 70);
        if (cameraPivot) cameraPivot.localEulerAngles = new Vector3(pitch, 0, 0);

        if (pad.GetDown(PadButton.R3)) crouch = !crouch;
        float speed = crouch ? walk * 0.5f : pad.Get(PadButton.L3) ? sprint : walk;
        var move = (transform.right * pad.Move.x + transform.forward * pad.Move.y) * speed;

        if (body.isGrounded && fall < 0) fall = -2;
        if (body.isGrounded && pad.GetDown(PadButton.Cross)) {
            fall = Mathf.Sqrt(-2 * gravity * jumpHeight);
            pad.Vibrate(30);
        }
        fall += gravity * Time.deltaTime;
        body.Move((move + Vector3.up * fall) * Time.deltaTime);

        // Add your own actions here
        if (pad.GetDown(PadButton.Circle)) Debug.Log("Interact");
        if (pad.GetDown(PadButton.R2)) Debug.Log("Attack");
        if (pad.GetDown(PadButton.Options)) Debug.Log("Pause");
    }
}
