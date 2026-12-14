using UnityEngine;

[CreateAssetMenu(fileName = "ApiKeyConfig", menuName = "Server Unity/API Key Config")]
public class ApiKeyConfig : ScriptableObject
{
    [SerializeField] private string apiKey;

    public string ApiKey
    {
        get { return apiKey; }
    }
}
